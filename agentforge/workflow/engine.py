"""
AgentForge 五阶段工作流引擎
使用 Claude Agent SDK 实现自动化智能体部署
"""

import asyncio
import uuid
import json
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

from claude_agent_sdk import (
    ClaudeSDKClient,
    ClaudeAgentOptions,
    AssistantMessage,
    TextBlock,
    ResultMessage,
    HookMatcher,
)

from agentforge import Config
from agentforge.database.models import (
    WorkflowContext, IntentAnalysisResult, ResourceCheckResult,
    BuildResult, ValidationResult, SaveLibraryResult
)
from agentforge.utils.logger import WorkflowLogger
from agentforge.mcp_servers import create_docker_mcp_server, create_database_mcp_server
from agentforge.database.workflow_db import WorkflowSnapshot, get_workflow_database


def load_mcp_config() -> dict:
    """
    从 .mcp.json 加载 MCP 配置

    Returns:
        dict: MCP 服务器配置字典
    """
    mcp_json_path = Config.MCP_JSON_PATH
    if not mcp_json_path.exists():
        return {}

    try:
        with open(mcp_json_path, encoding="utf-8") as f:
            config = json.load(f)
        return config.get("mcpServers", {})
    except (json.JSONDecodeError, IOError) as e:
        # 如果加载失败，返回空字典
        return {}

# 导入系统提示词和Schema
from agentforge.workflow.prompts import (
    INTENT_SYSTEM_PROMPT,
    RESOURCE_CHECK_SYSTEM_PROMPT,
    RESOURCE_BUILD_SYSTEM_PROMPT,
    VALIDATION_SYSTEM_PROMPT,
    SAVE_LIBRARY_SYSTEM_PROMPT,
    get_intent_schema,
    get_resource_check_schema,
    get_save_library_schema,
)


def safe_json_dumps(obj: Any, ensure_ascii: bool = False) -> str:
    """
    安全的 JSON 序列化，处理 datetime 等不可序列化的对象
    """
    def serialize(obj):
        if isinstance(obj, datetime):
            return obj.isoformat()
        elif hasattr(obj, '__dict__'):
            return obj.__dict__
        elif hasattr(obj, 'model_dump'):
            return obj.model_dump()
        else:
            return str(obj)

    return json.dumps(obj, ensure_ascii=ensure_ascii, default=serialize)


class WorkflowEngine:
    """
    五阶段工作流引擎

    阶段 1: Intent Analysis - 意图分析
    阶段 2: Resource Check - 资源检查&准备
    阶段 3: Resource Build - 资源构建
    阶段 4: Validation - 验证
    阶段 5: Save Library - 保存到资源库
    """

    def __init__(self, validation_mode: str = "auto", resume_from: Optional[str] = None,
                 snapshot: Optional[WorkflowSnapshot] = None, resume_stage: Optional[str] = None):
        """
        初始化工作流引擎

        Args:
            validation_mode: 验证模式，"auto" 自动验证，"manual" 手动验证
            resume_from: 要恢复的工作流 ID，用于断点续传
            snapshot: 直接传入的工作流快照（与 resume_from 二选一）
            resume_stage: 从哪个阶段开始恢复（覆盖快照中的 current_stage）
        """
        self.validation_mode = validation_mode
        self.resume_from = resume_from
        self.resume_stage = resume_stage
        self.logger: Optional[WorkflowLogger] = None
        self.workflow_context: Optional[WorkflowContext] = None
        self.snapshot: Optional[WorkflowSnapshot] = snapshot

        # 如果指定了恢复的工作流ID，加载快照
        if resume_from and not snapshot:
            self.snapshot = get_workflow_database().get_snapshot(resume_from)
            if not self.snapshot:
                raise ValueError(f"找不到工作流快照: {resume_from}")

        # 如果指定了 resume_stage，更新快照的 current_stage
        if self.snapshot and resume_stage:
            self.snapshot.current_stage = resume_stage

    async def run(self, user_input: Optional[str] = None) -> WorkflowContext:
        """运行完整工作流"""
        # 恢复模式
        if self.snapshot:
            return await self._resume_workflow()

        # 新建模式
        # 创建工作流 ID 和日志
        workflow_id = str(uuid.uuid4())
        self.logger = WorkflowLogger(workflow_id)
        self.workflow_context = WorkflowContext(
            workflow_id=workflow_id,
            user_input=user_input
        )

        self.logger.start_workflow(user_input)

        try:
            # 阶段 1: 意图分析
            intent_result = await self._stage_intent_analysis()
            if not intent_result.is_relevant:
                self.workflow_context.error_message = intent_result.rejection_reason
                self.logger.end_workflow("rejected", {"reason": intent_result.rejection_reason})
                self._save_snapshot_failed()
                return self.workflow_context

            # 阶段 2: 资源检查
            resource_result = await self._stage_resource_check(intent_result)

            # 阶段 3: 资源构建
            build_result = await self._stage_resource_build(intent_result, resource_result)

            # 阶段 4: 验证
            validation_result = await self._stage_validation(build_result)

            # 阶段 5: 保存到资源库
            if validation_result.success:
                await self._stage_save_library(
                    intent_result,
                    resource_result,
                    build_result,
                    validation_result
                )
                self.logger.end_workflow("success", {
                    "agent_name": build_result.agent_built.get("name") if build_result.agent_built else None
                })
            else:
                self.logger.end_workflow("failed", {
                    "reason": validation_result.test_results,
                    "attempts": validation_result.attempts
                })

        except Exception as e:
            self.logger.log_error(f"工作流执行错误: {e}", exc_info=True)
            self.workflow_context.error_message = str(e)
            self.logger.end_workflow("error", {"error": str(e)})
            self._save_snapshot_failed()

        return self.workflow_context

    async def _resume_workflow(self) -> WorkflowContext:
        """从快照恢复工作流"""
        snapshot = self.snapshot

        # 确定从哪个阶段开始恢复
        resume_stage = self.resume_stage or snapshot.current_stage

        # 根据恢复阶段，调整 stages_completed 列表
        # 如果要从某个阶段重新开始，需要将该阶段及之后的阶段从 completed 中移除
        stages_to_run = []
        stage_order = ["intent_analysis", "resource_check", "resource_build", "validation", "save_library"]

        # 找到 resume_stage 在阶段顺序中的位置
        if resume_stage in stage_order:
            resume_idx = stage_order.index(resume_stage)
            stages_to_run = stage_order[resume_idx:]
        else:
            # 默认从当前阶段继续
            stages_to_run = [resume_stage] if resume_stage else []

        # 调整 stages_completed - 移除需要重新执行的阶段
        adjusted_stages_completed = snapshot.stages_completed.copy()
        for stage in stages_to_run:
            if stage in adjusted_stages_completed:
                adjusted_stages_completed.remove(stage)

        # 使用原有的 workflow_id，但创建新的日志会话
        old_workflow_id = snapshot.workflow_id
        self.logger = WorkflowLogger(old_workflow_id)
        self.workflow_context = WorkflowContext(
            workflow_id=old_workflow_id,
            user_input=snapshot.user_input,
            stages_completed=adjusted_stages_completed,
            current_stage=resume_stage,
            stages_failed=[]
        )

        self.logger.start_workflow(f"[断点续传 从 '{resume_stage}'] {snapshot.user_input}")

        try:
            # 阶段 1: 意图分析
            if "intent_analysis" in stages_to_run or not snapshot.intent_analysis:
                intent_result = await self._stage_intent_analysis()
            else:
                from agentforge.database.models import IntentAnalysisResult
                intent_result = IntentAnalysisResult(**snapshot.intent_analysis)

            if not intent_result.is_relevant:
                self.workflow_context.error_message = intent_result.rejection_reason
                self.logger.end_workflow("rejected", {"reason": intent_result.rejection_reason})
                self._save_snapshot_failed()
                return self.workflow_context

            # 阶段 2: 资源检查
            if "resource_check" in stages_to_run or not snapshot.resource_check:
                resource_result = await self._stage_resource_check(intent_result)
            else:
                from agentforge.database.models import ResourceCheckResult
                resource_result = ResourceCheckResult(**snapshot.resource_check)

            # 阶段 3: 资源构建
            if "resource_build" in stages_to_run or not snapshot.resource_build:
                build_result = await self._stage_resource_build(intent_result, resource_result)
            else:
                from agentforge.database.models import BuildResult
                build_result = BuildResult(**snapshot.resource_build)

            # 阶段 4: 验证
            if "validation" in stages_to_run or not snapshot.validation:
                validation_result = await self._stage_validation(build_result)
            else:
                from agentforge.database.models import ValidationResult
                validation_result = ValidationResult(**snapshot.validation)

            # 阶段 5: 保存到资源库
            if validation_result.success:
                if "save_library" in stages_to_run or "save_library" not in snapshot.stages_completed:
                    await self._stage_save_library(
                        intent_result,
                        resource_result,
                        build_result,
                        validation_result
                    )
                self.logger.end_workflow("success", {
                    "agent_name": build_result.agent_built.get("name") if build_result.agent_built else None,
                    "resumed": True,
                    "resumed_from": resume_stage
                })
            else:
                self.logger.end_workflow("failed", {
                    "reason": validation_result.test_results,
                    "attempts": validation_result.attempts,
                    "resumed": True,
                    "resumed_from": resume_stage
                })

        except Exception as e:
            self.logger.log_error(f"工作流执行错误: {e}", exc_info=True)
            self.workflow_context.error_message = str(e)
            self.logger.end_workflow("error", {"error": str(e), "resumed": True})
            self._save_snapshot_failed()

        return self.workflow_context

    def _get_next_stage(self, current_stage: str) -> str:
        """获取下一个要执行的阶段"""
        stage_order = [
            "intent_analysis",
            "resource_check",
            "resource_build",
            "validation",
            "save_library"
        ]
        try:
            idx = stage_order.index(current_stage)
            return stage_order[idx + 1]
        except (ValueError, IndexError):
            return stage_order[0]

    def _save_snapshot_failed(self):
        """保存失败的工作流快照"""
        if not self.workflow_context:
            return

        snapshot = WorkflowSnapshot(
            workflow_id=self.workflow_context.workflow_id,
            user_input=self.workflow_context.user_input,
            current_stage=self.workflow_context.current_stage,
            stages_completed=self.workflow_context.stages_completed,
            stages_failed=self.workflow_context.stages_failed,
            error_message=self.workflow_context.error_message,
            intent_analysis=self.workflow_context.intent_analysis,
            resource_check=self.workflow_context.resource_check,
            resource_build=self.workflow_context.resource_build,
            validation=self.workflow_context.validation,
            output_directory=self.workflow_context.resource_build.get("output_dir") if self.workflow_context.resource_build else None
        )

        get_workflow_database().save_snapshot(snapshot)

    async def _stage_intent_analysis(self) -> IntentAnalysisResult:
        """阶段 1: 意图分析"""
        stage_name = "intent_analysis"
        self.logger.start_stage(stage_name, {"user_input": self.workflow_context.user_input})

        # 配置意图分析智能体
        options = self._create_agent_options(
            stage=stage_name,
            system_prompt=INTENT_SYSTEM_PROMPT,
            allowed_tools=["Read", "Write", "Grep", "Glob"],
            structured_output=get_intent_schema()
        )

        # 执行意图分析
        prompt = f"""请分析以下用户输入：

{self.workflow_context.user_input}

判断是否与"创建 AI 智能体"相关，并提取关键信息。

你已启用结构化输出，工作流会自动验证并返回符合 JSON Schema 的结果。"""

        result = await self._execute_agent_with_structured_output(
            options=options,
            prompt=prompt,
            agent_name="intent-analyst",
            stage=stage_name,
            schema=get_intent_schema()
        )

        # 严格处理：结构化输出必须存在，否则抛出异常
        if result is None:
            error_msg = "意图分析失败：无法获取有效的结构化输出。智能体未返回符合 JSON Schema 的结果。"
            self.logger.log_error(error_msg)
            raise ValueError(error_msg)

        intent_result = IntentAnalysisResult(**result)
        self.logger.log_info(
            f"意图分析结果: {intent_result.agent_type}, "
            f"信源: {intent_result.required_sources}, "
            f"框架: {intent_result.framework_preference}, "
            f"置信度: {intent_result.confidence}"
        )

        # 保存原始结果（直接存储 dict，序列化在保存快照时处理）
        self.workflow_context.intent_analysis = intent_result.__dict__
        self.workflow_context.stages_completed.append(stage_name)

        self.logger.end_stage("success", {"result": intent_result.__dict__})
        return intent_result

    async def _stage_resource_check(self, intent: IntentAnalysisResult) -> ResourceCheckResult:
        """阶段 2: 资源检查&准备"""
        stage_name = "resource_check"
        self.logger.start_stage(stage_name, {"intent": intent.__dict__})

        options = self._create_agent_options(
            stage=stage_name,
            system_prompt=RESOURCE_CHECK_SYSTEM_PROMPT,
            allowed_tools=[
                "Read", "Write", "Grep", "Glob",
                "mcp__database__query_sources",
                "mcp__database__query_agents",
                "mcp__web-search__search",
                # 外部 MCP 工具
                "mcp__web-search-prime__webSearchPrime",
                "mcp__web-reader__webReader",
                "mcp__zread__search_doc",
                "mcp__zread__get_repo_structure",
                "mcp__zread__read_file",
            ],
            structured_output=get_resource_check_schema(),
            include_external_mcps=True,
            max_turns=50  # 资源检查阶段需要大量搜索和文档阅读，增加轮次限制
        )

        prompt = f"""根据以下意图分析结果，查找合适的资源配置：

意图分析结果：
{json.dumps(intent.__dict__, ensure_ascii=False, indent=2)}

请执行以下任务：
1. 查询数据库，寻找历史上成功的配置
2. 如果数据库没有结果，使用网络搜索和文档阅读查找最佳实践：
   - 使用 `mcp__web-search-prime__webSearchPrime` 搜索 "{intent.agent_type} {intent.framework_preference} best practices"
   - 使用 `mcp__zread__search_doc` 搜索相关框架的 GitHub 仓库文档
   - 使用 `mcp__web-reader__webReader` 阅读官方文档了解真实用法
3. 返回整合后的资源配置

你已启用结构化输出，工作流会自动验证并返回符合 JSON Schema 的结果。"""

        result = await self._execute_agent_with_structured_output(
            options=options,
            prompt=prompt,
            agent_name="resource-checker",
            stage=stage_name,
            schema=get_resource_check_schema()
        )

        # 严格处理：结构化输出必须存在，否则抛出异常
        if result is None:
            error_msg = "资源检查失败：无法获取有效的结构化输出。智能体未返回符合 JSON Schema 的结果。"
            self.logger.log_error(error_msg)
            raise ValueError(error_msg)

        resource_result = ResourceCheckResult(**result)

        # 增强：收集同框架参考智能体
        if intent.framework_preference and intent.framework_preference != "auto":
            from agentforge.database.database import DatabaseFactory
            agent_db = DatabaseFactory.get_agent_database()

            # 查询同框架的所有智能体
            same_framework = agent_db.find_by_framework(intent.framework_preference)

            # 转换为字典格式并过滤掉当前已包含的
            for agent in same_framework:
                agent_dict = {
                    "name": agent.name,
                    "framework": agent.framework,
                    "sources": [],  # TODO: 可以从 source_db 获取名称
                    "output_directory": agent.output_directory_path,
                    "success_count": agent.success_count
                }
                # 避免重复添加
                if not any(a.get('name') == agent_dict['name'] for a in resource_result.same_framework_agents):
                    resource_result.same_framework_agents.append(agent_dict)

            self.logger.log_info(
                f"资源检查完成: {len(resource_result.sources)} 个信源, "
                f"{len(resource_result.admin_tools)} 个管理工具, "
                f"{len(resource_result.same_framework_agents)} 个同框架参考"
            )
        else:
            self.logger.log_info(
                f"资源检查完成: {len(resource_result.sources)} 个信源, "
                f"{len(resource_result.admin_tools)} 个管理工具"
            )

        # 保存原始结果（直接存储 dict，序列化在保存快照时处理）
        self.workflow_context.resource_check = resource_result.__dict__
        self.workflow_context.stages_completed.append(stage_name)

        self.logger.end_stage("success", {"sources": len(resource_result.sources)})
        return resource_result

    async def _stage_resource_build(
        self,
        intent: IntentAnalysisResult,
        resources: ResourceCheckResult
    ) -> BuildResult:
        """阶段 3: 资源构建"""
        stage_name = "resource_build"
        self.logger.start_stage(stage_name, {
            "intent": intent.__dict__,
            "resources": resources.__dict__
        })

        # 创建输出目录
        output_dir = Config.OUTPUT_DIR / f"wf_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{self.workflow_context.workflow_id[:8]}"
        output_dir.mkdir(parents=True, exist_ok=True)

        # 完全匹配时直接复制源码（拿来即用）
        # 注意：只有当历史智能体的信源配置与用户需求的信源完全一致时，才直接复制代码
        match_type = getattr(resources, 'match_type', 'none')
        if match_type == "full" and resources.agents:
            agent = resources.agents[0]  # 完全匹配的第一个智能体
            source_output_dir = agent.get('output_directory', '') if isinstance(agent, dict) else getattr(agent, 'output_directory', '')

            # 进一步验证：检查历史智能体的信源是否与用户需求完全一致
            # 通过检查智能体的 source_ids 来判断是否真正完全匹配

            # 获取匹配到的信源 ID 列表
            matched_source_ids = []
            for s in resources.sources:
                sid = s.get('id', '') if isinstance(s, dict) else getattr(s, 'id', '')
                if sid:
                    matched_source_ids.append(sid)

            # 获取智能体的 source_ids（关联的信源）
            agent_source_ids = agent.get('source_ids', []) if isinstance(agent, dict) else getattr(agent, 'source_ids', [])

            # 判断是否真正完全匹配
            # 首先检查：如果任一数组为空，说明数据不完整，不直接复制
            if not matched_source_ids or not agent_source_ids:
                sources_fully_match = False
                self.logger.log_info(f"数据不完整（matched_source_ids={matched_source_ids}, agent_source_ids={agent_source_ids}），走生成流程")
            else:
                # 正常的判断逻辑：智能体的 source_ids 必须包含所有匹配到的信源 ID
                agent_source_ids_set = set(agent_source_ids) if agent_source_ids else set()
                matched_source_ids_set = set(matched_source_ids)
                sources_fully_match = matched_source_ids_set.issubset(agent_source_ids_set) and len(matched_source_ids) == len(agent_source_ids)

            self.logger.log_info(f"完全匹配检查: 智能体关联的信源ID={agent_source_ids}, 匹配到的信源ID={matched_source_ids}, 结果={sources_fully_match}")

            if sources_fully_match and source_output_dir:
                source_path = Path(source_output_dir)
                # 检查源码路径是否存在
                if source_path.exists() and (source_path / "docker-compose.yml").exists():
                    self.logger.log_info(f"信源完全匹配，直接复制源码: {source_output_dir} -> {output_dir}")

                    # 复制所有文件
                    import shutil
                    try:
                        # 复制所有文件和目录
                        for item in source_path.iterdir():
                            if item.is_file():
                                shutil.copy2(item, output_dir / item.name)
                            elif item.is_dir():
                                shutil.copytree(item, output_dir / item.name, dirs_exist_ok=True)

                        self.logger.log_info(f"源码复制完成！跳过生成流程，直接进入验证阶段")

                        # 构建结果
                        build_result = BuildResult(
                            output_directory=str(output_dir),
                            docker_compose_path=str(output_dir / "docker-compose.yml"),
                            sources_built=[],
                            admin_tools_built=[],
                            agent_built={
                                "directory": str(output_dir / "agent" if (output_dir / "agent").exists() else output_dir),
                                "files": [f.name for f in (output_dir / "agent").iterdir()] if (output_dir / "agent").exists() else []
                            }
                        )

                        self.workflow_context.resource_build = {"output_dir": str(output_dir), "copied": True}
                        self.workflow_context.stages_completed.append(stage_name)
                        self.logger.end_stage("success", {"copied_from": source_output_dir})
                        return build_result

                    except Exception as e:
                        self.logger.log_warning(f"源码复制失败: {e}，将走生成流程")
                else:
                    self.logger.log_warning(f"源码路径不存在或无效: {source_output_dir}，将走生成流程")
            else:
                # 信源不完全匹配，走生成流程
                self.logger.log_info(f"信源部分匹配（用户需求: {required_sources}, 匹配到: {matched_source_names}），将基于匹配到的信息生成代码")
        else:
            # 非 full 匹配，走生成流程
            self.logger.log_info(f"匹配类型: {match_type}，将基于匹配到的信息生成代码")

        options = self._create_agent_options(
            stage=stage_name,
            system_prompt=RESOURCE_BUILD_SYSTEM_PROMPT,
            allowed_tools=[
                "Read", "Write", "Edit", "Grep", "Glob", "Bash", "TodoWrite",
                "mcp__web-search__search",
                # 外部 MCP 工具 - 用于搜索和阅读真实文档
                "mcp__web-search-prime__webSearchPrime",
                "mcp__web-reader__webReader",
                "mcp__zread__search_doc",
                "mcp__zread__get_repo_structure",
                "mcp__zread__read_file",
            ],
            cwd=str(output_dir),
            include_external_mcps=True,
            max_turns=50  # 统一设置 max_turns=50
        )

        # 构建搜索提示
        search_hints = []
        if resources.sources:
            for source in resources.sources:
                # 兼容字典和对象两种格式
                source_type = source.get('type') if isinstance(source, dict) else getattr(source, 'type', None)
                if source_type:
                    search_hints.append(f"- {source_type}: docker compose 部署最佳实践")
        if intent.framework_preference:
            search_hints.append(f"- {intent.framework_preference} 框架的官方文档和示例")

        # 获取 match_type 和相关信息
        match_type = getattr(resources, 'match_type', 'none')
        agents = getattr(resources, 'agents', [])
        admin_tools = getattr(resources, 'admin_tools', [])
        same_framework_agents = getattr(resources, 'same_framework_agents', [])

        # 获取分别匹配信息
        sources_match_info = getattr(resources, 'sources_match_info', None)
        framework_match_info = getattr(resources, 'framework_match_info', None)
        admin_tools_match_info = getattr(resources, 'admin_tools_match_info', None)

        # 增强的参考代码信息构建
        reference_code_info = self._build_reference_code_info(
            match_type, resources.sources, agents, admin_tools, same_framework_agents,
            sources_match_info, framework_match_info, admin_tools_match_info
        )

        prompt = f"""根据以下信息生成智能体部署文件：

## 意图分析
{json.dumps(intent.__dict__, ensure_ascii=False, indent=2)}

## 资源配置
{json.dumps(resources.__dict__, ensure_ascii=False, indent=2)}

## 匹配类型
{match_type}
{reference_code_info}

## 输出目录
{output_dir}

## 【重要】工作流程

请按以下步骤执行：

1. **使用 TodoWrite** 创建任务列表跟踪进度

2. **搜索并了解真实用法**（这是关键步骤！）：
   - 使用 `mcp__web-search-prime__webSearchPrime` 搜索：
{chr(10).join(search_hints) if search_hints else "   - 各组件的 docker compose 部署最佳实践"}
   - 使用 `mcp__zread__search_doc` 搜索框架的 GitHub 仓库文档
   - 使用 `mcp__web-reader__webReader` 阅读官方文档
   - **特别注意**：OpenHands 不是传统的 LLM 框架，需要了解它的真实工作方式

3. **基于搜索结果生成配置**（不要盲目套模板！）：
   - 生成 docker-compose.yml
   - 生成智能体代码（agent/app.py）
   - 生成 Dockerfile 和 requirements.txt
   - 生成 DEPLOYMENT.md 部署指导文档

## 重要提示
- 使用 Docker Compose v2 格式: `docker compose up -d`（无 -）
- 智能体需要提供 HTTP API 接口: POST /api/chat
- 请求格式: {{"payload": "用户输入"}}
- 响应格式: {{"response": "...", "metadata": {{}}}}
- 端口配置：直接使用常用端口（Redis: 6379, MySQL: 3306, PostgreSQL: 5432, MongoDB: 27017, Agent: 8000）

## DEPLOYMENT.md 必须包含

1. **项目概述**：简要描述这个智能体的用途
2. **服务列表**：列出 docker-compose.yml 中的所有服务及端口
3. **快速启动**：环境变量说明 + 启动命令
4. **智能体 API 使用**：端点地址 + 请求示例
5. **管理工具访问**：各管理工具的访问地址和登录信息
6. **常用操作**：查看日志、停止、重启等命令
7. **故障排查**：常见问题和解决方案

请确保 DEPLOYMENT.md 中的信息与实际生成的配置一致。"""

        # 资源构建阶段不需要结构化输出，因为主要是文件生成
        await self._execute_agent(
            options=options,
            prompt=prompt,
            agent_name="resource-builder",
            stage=stage_name
        )

        # 解析构建结果
        build_result = BuildResult(
            output_directory=str(output_dir)
        )

        # 检查生成的文件
        compose_file = output_dir / "docker-compose.yml"
        if compose_file.exists():
            build_result.docker_compose_path = str(compose_file)
            self.logger.log_info(f"已生成: {compose_file}")

        agent_dir = output_dir / "agent"
        if agent_dir.exists():
            build_result.agent_built = {
                "directory": str(agent_dir),
                "files": [f.name for f in agent_dir.iterdir() if f.is_file()]
            }

        # 检查是否生成了部署文档
        deployment_doc = output_dir / "DEPLOYMENT.md"
        if deployment_doc.exists():
            self.logger.log_info(f"已生成部署指导文档: {deployment_doc}")
        else:
            self.logger.log_warning(f"未找到部署指导文档，请手动创建: {deployment_doc}")

        self.workflow_context.resource_build = {"output_dir": str(output_dir)}
        self.workflow_context.stages_completed.append(stage_name)

        self.logger.end_stage("success", {"output_dir": str(output_dir)})
        return build_result

    def _build_reference_code_info(
        self,
        match_type: str,
        sources: List,
        agents: List,
        admin_tools: List,
        same_framework_agents: List,
        sources_match_info=None,
        framework_match_info=None,
        admin_tools_match_info=None
    ) -> str:
        """构建参考代码信息（统一参考结构）"""
        info = ""

        # 【新】使用分别匹配信息构建参考
        if sources_match_info or framework_match_info or admin_tools_match_info:
            info = "\n## 【资源匹配情况】\n\n"

            # 信源匹配信息
            if sources_match_info:
                matched = sources_match_info.get('matched_count', 0) if isinstance(sources_match_info, dict) else getattr(sources_match_info, 'matched_count', 0)
                total = sources_match_info.get('total_required', 0) if isinstance(sources_match_info, dict) else getattr(sources_match_info, 'total_required', 0)
                names = sources_match_info.get('matched_names', []) if isinstance(sources_match_info, dict) else getattr(sources_match_info, 'matched_names', [])
                info += f"### 信源匹配: {matched}/{total}\n"
                if names:
                    info += f"已匹配: {', '.join(names)}\n"
                info += "\n"

            # 框架匹配信息
            if framework_match_info:
                matched = framework_match_info.get('matched', False) if isinstance(framework_match_info, dict) else getattr(framework_match_info, 'matched', False)
                fw_name = framework_match_info.get('framework_name', '') if isinstance(framework_match_info, dict) else getattr(framework_match_info, 'framework_name', '')
                info += f"### 框架匹配: {'是' if matched else '否'}\n"
                if fw_name:
                    info += f"框架: {fw_name}\n"
                info += "\n"

            # 管理工具匹配信息
            if admin_tools_match_info:
                matched = admin_tools_match_info.get('matched_count', 0) if isinstance(admin_tools_match_info, dict) else getattr(admin_tools_match_info, 'matched_count', 0)
                available = admin_tools_match_info.get('available_count', 0) if isinstance(admin_tools_match_info, dict) else getattr(admin_tools_match_info, 'available_count', 0)
                info += f"### 管理工具匹配: {matched}/{available}\n\n"

        # 兼容旧的 match_type 逻辑
        if match_type == "full" and agents:
            if not info:
                info = "\n## 【完全匹配】可复用的现有代码\n\n"
            info += f"数据库中存在完全匹配的智能体配置，可以参考现有代码：\n\n"
            for agent in agents:
                if isinstance(agent, dict):
                    agent_name = agent.get('name', 'unknown')
                    agent_output_dir = agent.get('output_directory', '')
                    framework = agent.get('framework', '')
                    success_count = agent.get('success_count', 0)
                else:
                    agent_name = getattr(agent, 'name', 'unknown')
                    agent_output_dir = getattr(agent, 'output_directory', '')
                    framework = getattr(agent, 'framework', '')
                    success_count = getattr(agent, 'success_count', 0)
                info += f"- **智能体名称**: {agent_name}\n"
                info += f"  - **框架**: {framework}\n"
                info += f"  - **成功次数**: {success_count}\n"
                info += f"  - **代码路径**: {agent_output_dir}\n"
                if agent_output_dir:
                    info += f"  - **操作**: 使用 Read 工具读取 {agent_output_dir} 中的文件，参考或复制代码结构\n\n"

        elif match_type == "partial" or sources or admin_tools or same_framework_agents:
            if not info:
                info = "\n## 【部分匹配】可复用的现有资源\n\n"
                info += f"数据库中存在部分匹配的配置，请充分利用以下资源：\n\n"

            # 1. 匹配上的信源
            if sources:
                info += "### 匹配的信源配置\n\n"
                for source in sources:
                    if isinstance(source, dict):
                        source_name = source.get('name', 'unknown')
                        source_type = source.get('type', '')
                        source_output_dir = source.get('output_directory', '')
                        from_db = source.get('from_database', False)
                        docker_image = source.get('docker_image', '')
                        port = source.get('port', '')
                        success_count = source.get('success_count', 0)
                        fixes_count = source.get('fixes_count', 0)
                        fixes_applied = source.get('fixes_applied', [])
                        matched = source.get('matched', False)
                    else:
                        source_name = getattr(source, 'name', 'unknown')
                        source_type = getattr(source, 'type', '')
                        source_output_dir = getattr(source, 'output_directory', '')
                        from_db = getattr(source, 'from_database', False)
                        docker_image = getattr(source, 'docker_image', '')
                        port = getattr(source, 'port', '')
                        success_count = getattr(source, 'success_count', 0)
                        fixes_count = getattr(source, 'fixes_count', 0)
                        fixes_applied = getattr(source, 'fixes_applied', [])
                        matched = getattr(source, 'matched', False)

                    match_indicator = "[已匹配]" if matched else "[新增]"
                    info += f"- {match_indicator} **{source_name}** ({source_type})\n"
                    info += f"  - Docker镜像: {docker_image}\n"
                    if port:
                        info += f"  - 端口: {port}\n"
                    info += f"  - 成功次数: {success_count}\n"
                    if source_output_dir:
                        info += f"  - 代码路径: {source_output_dir}\n"
                        info += f"  - 操作: 使用 Read 工具读取参考\n"
                    if fixes_count > 0:
                        info += f"  - [注意] 历史修复: {fixes_count} 条 (注意避免重复错误)\n"
                        for fix in fixes_applied[:3]:  # 最多显示 3 条
                            issue = getattr(fix, 'issue', str(fix))
                            info += f"    - {issue[:80]}...\n"
                    info += "\n"

            # 2. 匹配上的管理工具
            if admin_tools:
                info += "### 可用的管理工具\n\n"
                for tool in admin_tools:
                    if isinstance(tool, dict):
                        tool_name = tool.get('name', 'unknown')
                        tool_type = tool.get('type', '')
                        tool_output_dir = tool.get('output_directory', '')
                        access_url = tool.get('access_url', '')
                        success_count = tool.get('success_count', 0)
                        matched = tool.get('matched', False)
                    else:
                        tool_name = getattr(tool, 'name', 'unknown')
                        tool_type = getattr(tool, 'type', '')
                        tool_output_dir = getattr(tool, 'output_directory', '')
                        access_url = getattr(tool, 'access_url', '')
                        success_count = getattr(tool, 'success_count', 0)
                        matched = getattr(tool, 'matched', False)

                    match_indicator = "[已匹配]" if matched else "[新增]"
                    info += f"- {match_indicator} **{tool_name}** ({tool_type})\n"
                    if access_url:
                        info += f"  - 访问方式: {access_url}\n"
                    info += f"  - 成功次数: {success_count}\n"
                    if tool_output_dir:
                        info += f"  - 代码路径: {tool_output_dir}\n"
                    info += "\n"

            # 3. 同框架参考案例
            if same_framework_agents:
                info += "### 同框架参考智能体\n\n"
                info += f"以下使用相同框架的智能体可供参考架构设计:\n\n"
                for agent in same_framework_agents[:5]:  # 最多显示 5 个
                    if isinstance(agent, dict):
                        agent_name = agent.get('name', 'unknown')
                        framework = agent.get('framework', '')
                        agent_output_dir = agent.get('output_directory', '')
                        agent_sources = agent.get('sources', [])
                        success_count = agent.get('success_count', 0)
                    else:
                        agent_name = getattr(agent, 'name', 'unknown')
                        framework = getattr(agent, 'framework', '')
                        agent_output_dir = getattr(agent, 'output_directory', '')
                        agent_sources = getattr(agent, 'sources', [])
                        success_count = getattr(agent, 'success_count', 0)

                    info += f"- **{agent_name}**\n"
                    info += f"  - 框架: {framework}\n"
                    if agent_sources:
                        info += f"  - 信源: {', '.join(agent_sources)}\n"
                    info += f"  - 成功次数: {success_count}\n"
                    if agent_output_dir:
                        info += f"  - 代码路径: {agent_output_dir}\n"
                    info += "\n"

        elif match_type == "none":
            if not info:
                info = "\n## 【无匹配】需要从零构建\n\n"
                info += "数据库中没有匹配的配置，需要从零开始搜索和生成。\n"

            # 即使无匹配，也提供同框架参考
            if same_framework_agents:
                info += "\n### 同框架参考智能体\n\n"
                info += f"虽然没有信源匹配，但以下使用相同框架的智能体可供参考代码结构:\n\n"
                for agent in same_framework_agents[:3]:  # 最多显示 3 个
                    if isinstance(agent, dict):
                        agent_name = agent.get('name', 'unknown')
                        agent_output_dir = agent.get('output_directory', '')
                        framework = agent.get('framework', '')
                    else:
                        agent_name = getattr(agent, 'name', 'unknown')
                        agent_output_dir = getattr(agent, 'output_directory', '')
                        framework = getattr(agent, 'framework', '')

                    info += f"- **{agent_name}** ({framework}): {agent_output_dir}\n"

        return info

    async def _stage_validation(self, build: BuildResult) -> ValidationResult:
        """阶段 4: 验证 - 不使用结构化输出，从文本中解析验证结果"""
        stage_name = "validation"
        self.logger.start_stage(stage_name, {
            "build_result": build.__dict__
        })

        if self.validation_mode == "manual":
            self.logger.log_info("手动验证模式 - 请手动测试")
            self.logger.end_stage("pending", {"mode": "manual"})
            return ValidationResult(success=True, attempts=0)

        compose_file = build.docker_compose_path
        if not compose_file:
            self.logger.log_error("没有找到 docker-compose.yml 文件")
            self.logger.end_stage("failed", {"error": "No compose file"})
            return ValidationResult(success=False, attempts=0)

        max_retries = Config.MAX_VALIDATION_RETRIES
        fix_records = []
        test_results = []
        agent_test_input = None
        agent_test_output = None
        parsed_logs = None

        # 用于记录每轮的详细经验
        attempt_experience = []  # 每轮的经验记录

        for attempt in range(1, max_retries + 1):
            self.logger.log_info(f"验证尝试 {attempt}/{max_retries}")

            options = self._create_agent_options(
                stage=stage_name,
                system_prompt=VALIDATION_SYSTEM_PROMPT,
                allowed_tools=[
                    "Read", "Write", "Edit", "Bash", "Grep", "TodoWrite",
                    "mcp__docker__compose_up",
                    "mcp__docker__compose_down",
                    "mcp__docker__get_container_logs",
                    "mcp__docker__inspect_container",
                    "mcp__web-search__search",
                    # 外部 MCP 工具 - 用于搜索错误解决方案
                    "mcp__web-search-prime__webSearchPrime",
                    "mcp__web-reader__webReader",
                    "mcp__zread__search_doc",
                    "mcp__zread__get_repo_structure",
                    "mcp__zread__read_file",
                ],
                max_turns=100,  # 增加到100以支持更复杂的验证和增量修复记录
                max_buffer_size=10 * 1024 * 1024,  # 10MB 缓冲区，用于捕获容器日志和构建输出
                cwd=str(Path(compose_file).parent),
                include_external_mcps=True
            )

            # 构建多轮经验传递
            previous_experience = ""
            if attempt_experience:
                previous_experience = "\n## 历史经验总结（之前尝试过的方案）\n\n"
                for i, exp in enumerate(attempt_experience, 1):
                    previous_experience += f"### 之前尝试 {i}\n\n"
                    previous_experience += f"**遇到的问题**：\n{exp['issues']}\n\n"
                    previous_experience += f"**尝试的修复**：\n{exp['fixes']}\n\n"
                    previous_experience += f"**修复结果**：\n{exp['result']}\n\n"
                    if exp.get('logs'):
                        previous_experience += f"**相关日志**：\n```\n{exp['logs'][:500]}...\n```\n\n"
                previous_experience += "\n**关键学习**：\n"
                previous_experience += "- 仔细分析上述问题，避免重复相同的错误\n"
                previous_experience += "- 检查代码中是否已包含之前的修复，避免重复修改\n"
                previous_experience += "- 如果之前的修复没有生效，尝试不同的解决方案\n"
                previous_experience += "- 使用搜索工具查找官方文档了解正确用法\n"

            prompt = f"""请验证以下智能体部署：

## Docker Compose 文件
{compose_file}

## 验证任务
1. 启动容器: cd {Path(compose_file).parent} && docker compose up -d
2. 等待容器健康检查通过（最多等待 60 秒）
3. 使用 curl 测试智能体 API
4. 检查容器日志确认服务正常运行
5. 如果测试失败：
   - 使用 `mcp__web-search-prime__webSearchPrime` 搜索错误解决方案
   - 使用 `mcp__zread__search_doc` 查阅相关框架文档
   - 使用 `mcp__web-reader__webReader` 阅读官方文档
   - 分析问题并修复代码
   - **如果修改了服务配置、端口、管理工具等，同步更新 DEPLOYMENT.md**
6. 验证完成后清理容器: docker compose down -v

## 测试请求示例
```bash
curl -X POST http://localhost:8000/api/chat \\
  -H "Content-Type: application/json" \\
  -d '{{
    "payload": "你好，请介绍一下你自己"
  }}'
```

{previous_experience}

{f'## 本次尝试\\n\\n这是第 {attempt} 次尝试。' if attempt > 1 else '## 本次尝试\\n\\n这是第 1 次尝试，请完整执行验证流程。'}

## 【重要】最终报告格式要求

**无论验证成功还是失败，必须在最后使用以下精确格式输出报告：**

```
===验证报告开始===
验证状态: 成功 或 失败
智能体测试输入: [你发送给智能体的测试输入内容]
智能体测试输出: [智能体返回的原始响应内容]
容器日志: [相关容器日志摘要，如有错误]
修复的问题: [本次尝试中发现或修复的问题列表，每行一个，格式：问题描述 - 修复方案]
修改的文件: [本次修改的文件列表，用逗号分隔]
===验证报告结束===
```

**注意**：
1. 必须使用 "===验证报告开始===" 和 "===验证报告结束===" 包裹报告
2. 必须包含 "修复的问题:" 和 "修改的文件:" 这两个字段
3. 即使验证失败，也要报告你发现的问题
4. 报告格式必须严格遵守，用于多轮经验传递

必须执行 docker compose down -v 清理容器。"""

            # 不使用结构化输出，直接获取文本响应
            result_text = await self._execute_agent(
                options=options,
                prompt=prompt,
                agent_name="validator",
                stage=stage_name
            )

            # 记录完整输出
            self.logger.log_raw_output(f"{stage_name}_attempt_{attempt}", result_text, "validator_output")

            # 从文本中解析验证结果
            validation_success = False
            parsed_input = None
            parsed_output = None
            current_logs = None
            fixed_issues = []
            modified_files = []

            # 检查是否包含成功标志
            if "验证状态: 成功" in result_text or "验证成功" in result_text or "测试通过" in result_text:
                validation_success = True

            # 尝试提取智能体测试输入
            if "智能体测试输入:" in result_text:
                idx = result_text.find("智能体测试输入:")
                remaining = result_text[idx + 7:]
                lines = remaining.split('\n')
                for i, line in enumerate(lines[1:], 1):
                    if line.strip() and not line.startswith(' ') and not line.startswith('\t'):
                        parsed_input = '\n'.join(lines[1:i]).strip()
                        break
                if not parsed_input:
                    parsed_input = lines[1].strip() if len(lines) > 1 else ""

            # 尝试提取智能体测试输出
            if "智能体测试输出:" in result_text:
                idx = result_text.find("智能体测试输出:")
                remaining = result_text[idx + 7:]
                lines = remaining.split('\n')
                for i, line in enumerate(lines[1:], 1):
                    if line.strip() and not line.startswith(' ') and not line.startswith('\t') and not line.startswith('{'):
                        parsed_output = '\n'.join(lines[1:i]).strip()
                        break
                if not parsed_output and len(lines) > 1:
                    output_lines = []
                    for line in lines[1:]:
                        if line.strip() and (line.startswith('智能体测试输出:') or line.startswith('容器日志:') or line.startswith('修复的问题:') or line.startswith('修改的文件:') or line.startswith('===')):
                            break
                        output_lines.append(line)
                    parsed_output = '\n'.join(output_lines).strip() if output_lines else ""

            # 尝试提取容器日志
            if "容器日志:" in result_text:
                idx = result_text.find("容器日志:")
                remaining = result_text[idx + 5:]
                lines = remaining.split('\n')
                log_lines = []
                for line in lines[1:]:
                    if line.strip() and (line.startswith('修复的问题:') or line.startswith('修改的文件:') or line.startswith('===')):
                        break
                    log_lines.append(line)
                current_logs = '\n'.join(log_lines).strip() if log_lines else ""
                parsed_logs = current_logs

            # 【新增】解析增量修复记录（每修复一个问题立即输出的记录）
            incremental_fixes = []
            if "===增量修复记录===" in result_text:
                # 查找所有增量修复记录
                search_start = 0
                while True:
                    record_start = result_text.find("===增量修复记录===", search_start)
                    if record_start == -1:
                        break
                    record_end = result_text.find("===增量修复记录结束===", record_start)
                    if record_end == -1:
                        break

                    # 提取记录内容
                    record_content = result_text[record_start + 12:record_end].strip()

                    # 解析各个字段
                    issue = ""
                    solution = ""
                    file_path = ""
                    success = False

                    for line in record_content.split('\n'):
                        if line.startswith("问题描述:"):
                            issue = line.replace("问题描述:", "").strip()
                        elif line.startswith("解决方案:"):
                            solution = line.replace("解决方案:", "").strip()
                        elif line.startswith("修改的文件:"):
                            file_path = line.replace("修改的文件:", "").strip()
                        elif line.startswith("是否修复成功:"):
                            success_str = line.replace("是否修复成功:", "").strip().lower()
                            success = success_str in ["true", "是", "成功", "yes"]

                    if issue:  # 只要有问题描述就记录
                        incremental_fixes.append({
                            "issue": issue,
                            "solution": solution,
                            "file_path": file_path,
                            "success": success
                        })

                    search_start = record_end + 1

                # 记录解析到的增量修复
                if incremental_fixes:
                    self.logger.log_info(f"解析到 {len(incremental_fixes)} 条增量修复记录")
                    for fix in incremental_fixes:
                        self.logger.log_info(f"  - {fix['issue']}")

            # 尝试提取修复的问题（支持新旧两种格式）
            fixed_issues = []
            if "===验证报告" in result_text:
                # 新格式：使用 ===验证报告开始=== 和 ===验证报告结束=== 包裹
                report_start = result_text.find("===验证报告")
                report_end = result_text.find("===验证报告", report_start + 10)
                if report_end == -1:
                    report_end = result_text.find("===报告结束", report_start)
                if report_end > report_start:
                    report_content = result_text[report_start:report_end + 20]
                    # 提取修复的问题
                    if "修复的问题:" in report_content:
                        idx = report_content.find("修复的问题:")
                        remaining = report_content[idx + 5:]
                        # 找到下一个字段或结束标记
                        for end_marker in ["修改的文件:", "===报告结束", "===验证报告"]:
                            if end_marker in remaining:
                                remaining = remaining[:remaining.find(end_marker)]
                                break
                        issue_lines = [line.strip() for line in remaining.split('\n') if line.strip() and not line.startswith('修改的文件')]
                        fixed_issues = issue_lines
            elif "修复的问题:" in result_text:
                # 旧格式兼容
                idx = result_text.find("修复的问题:")
                remaining = result_text[idx + 5:]
                lines = remaining.split('\n')
                issue_lines = []
                for line in lines[1:]:
                    if line.strip() and (line.startswith('修改的文件:') or line.startswith('===')):
                        break
                    issue_lines.append(line)
                fixed_issues = [line.strip() for line in issue_lines if line.strip()]

            # 尝试提取修改的文件（支持新旧两种格式）
            modified_files = []
            if "===验证报告" in result_text:
                report_start = result_text.find("===验证报告")
                report_end = result_text.find("===验证报告", report_start + 10)
                if report_end == -1:
                    report_end = result_text.find("===报告结束", report_start)
                if report_end > report_start:
                    report_content = result_text[report_start:report_end + 20]
                    if "修改的文件:" in report_content:
                        idx = report_content.find("修改的文件:")
                        remaining = report_content[idx + 5:]
                        # 找到结束标记
                        for end_marker in ["===报告结束", "===验证报告"]:
                            if end_marker in remaining:
                                remaining = remaining[:remaining.find(end_marker)]
                                break
                        # 按逗号或换行分割
                        files = remaining.replace(',', '\n').split('\n')
                        modified_files = [f.strip() for f in files if f.strip() and not f.startswith('===') and '验证报告' not in f]
            elif "修改的文件:" in result_text:
                # 旧格式兼容
                idx = result_text.find("修改的文件:")
                remaining = result_text[idx + 5:]
                lines = remaining.split('\n')
                file_lines = []
                for line in lines[1:]:
                    if line.strip() and (line.startswith('===')):
                        break
                    file_lines.append(line.strip())
                modified_files = [f for f in file_lines if f and not f.startswith('-')]

            # 更新记录
            if parsed_input:
                agent_test_input = parsed_input
                self.logger.log_info(f"智能体测试输入: {agent_test_input[:500]}")
            if parsed_output:
                agent_test_output = parsed_output
                self.logger.log_info(f"智能体测试输出: {agent_test_output[:500]}")

            # 记录本轮经验
            current_experience = {
                'issues': '\n'.join([f"- {issue}" for issue in fixed_issues]) if fixed_issues else "无明显问题",
                'fixes': '\n'.join([f"- 修改了 {f}" for f in modified_files]) if modified_files else "未修改文件",
                'result': '成功' if validation_success else '失败',
                'logs': current_logs or ''
            }
            attempt_experience.append(current_experience)

            # 【新增】处理增量修复记录（优先处理，因为这些记录更详细）
            from agentforge.database.models import FixRecord
            if incremental_fixes:
                for fix in incremental_fixes:
                    fix_record = FixRecord(
                        issue=fix['issue'],
                        solution=fix.get('solution', ''),
                        file_path=fix.get('file_path', ''),
                        line_number=None,
                        original_code='',
                        fixed_code=''
                    )
                    # 避免重复添加相同的问题
                    if not any(existing.issue == fix_record.issue for existing in fix_records):
                        fix_records.append(fix_record)
                self.logger.log_info(f"增量修复记录: {len(incremental_fixes)} 条")

            if fixed_issues:
                for issue_str in fixed_issues:
                    # 只添加不在增量记录中的问题
                    if not any(existing.issue == issue_str for existing in fix_records):
                        fix_records.append(FixRecord(issue=issue_str, solution=""))
                self.logger.log_info(f"修复的问题: {fixed_issues}")

            if modified_files:
                self.logger.log_info(f"修改的文件: {modified_files}")

            # 检查curl测试是否成功（检查响应状态）
            if '"status_code": 200' in result_text or 'HTTP 200' in result_text or '200 OK' in result_text:
                test_results.append("curl测试返回200 OK")
                if not validation_success:
                    validation_success = True

            # 记录验证结果
            self.logger.log_info(
                f"验证尝试 {attempt}: {'成功' if validation_success else '失败'}"
            )

            # 如果验证成功，退出循环
            if validation_success:
                self.logger.log_info(f"验证成功！共尝试 {attempt} 次")
                break

            # 如果是最后一次尝试，记录最终结果
            if attempt >= max_retries:
                self.logger.log_warning(f"验证失败：已达到最大重试次数 {max_retries}")
                # 创建总结
                summary = self._create_validation_summary(
                    attempt, fix_records, test_results,
                    ValidationResult(success=False, attempts=attempt),
                    agent_test_input, agent_test_output,
                    attempt_experience
                )
                self.logger.log_info(f"验证总结:\n{summary}")
                break

        # 构造最终验证结果
        validation_result = ValidationResult(
            success=validation_success,
            attempts=attempt,
            test_results=test_results,
            fix_records=fix_records,
            agent_test_input=agent_test_input,
            agent_test_output=agent_test_output,
            container_logs=parsed_logs
        )

        # 保存原始结果（直接存储 dict，序列化在保存快照时处理）
        self.workflow_context.validation = validation_result.__dict__
        self.workflow_context.stages_completed.append(stage_name)

        self.logger.end_stage(
            "success" if validation_result.success else "failed",
            {"success": validation_result.success, "attempts": validation_result.attempts}
        )
        return validation_result

    def _create_validation_summary(
        self,
        attempts: int,
        fix_records: list,
        test_results: list[str],
        last_result: ValidationResult,
        agent_test_input: Optional[str] = None,
        agent_test_output: Optional[str] = None,
        attempt_experience: list = None
    ) -> str:
        """创建验证失败总结，用于人工处理"""
        summary = f"""========================================
验证失败总结
========================================

总尝试次数: {attempts}

"""
        # 添加详细的经验总结
        if attempt_experience:
            summary += "## 各轮尝试详情\n\n"
            for i, exp in enumerate(attempt_experience, 1):
                summary += f"### 第 {i} 次尝试\n"
                summary += f"遇到的问题:\n{exp['issues']}\n\n"
                summary += f"尝试的修复:\n{exp['fixes']}\n\n"
                summary += f"结果: {exp['result']}\n\n"
            summary += "\n"

        summary += "## 已尝试修复的问题\n"
        if fix_records:
            for fix in fix_records:
                summary += f"  - {fix.issue}\n"
        else:
            summary += "  (无)\n"

        summary += "\n## 测试结果\n"
        if test_results:
            for result in test_results:
                summary += f"  - {result}\n"
        else:
            summary += "  (无)\n"

        if agent_test_input:
            summary += f"\n## 智能体测试输入\n  {agent_test_input}\n"

        if agent_test_output:
            summary += f"\n## 智能体测试输出\n  {agent_test_output}\n"

        if last_result.container_logs:
            summary += f"\n## 容器日志\n{last_result.container_logs[:500]}...\n"

        summary += "\n## 建议的人工处理步骤\n"
        summary += "  1. 检查生成的代码文件\n"
        summary += "  2. 手动运行 docker compose up -d\n"
        summary += "  3. 查看容器日志: docker compose logs\n"
        summary += "  4. 根据错误信息修改代码\n"
        summary += "  5. 参考官方文档确认正确用法\n"

        summary += "========================================\n"
        return summary

    async def _stage_save_library(
        self,
        intent: IntentAnalysisResult,
        resources: ResourceCheckResult,
        build: BuildResult,
        validation: ValidationResult
    ) -> SaveLibraryResult:
        """阶段 5: 保存到资源库"""
        stage_name = "save_library"
        self.logger.start_stage(stage_name, {
            "validation_success": validation.success
        })

        options = self._create_agent_options(
            stage=stage_name,
            system_prompt=SAVE_LIBRARY_SYSTEM_PROMPT,
            allowed_tools=[
                "Read", "Write", "Grep", "Glob", "TodoWrite",
                # 查询工具（先查询再保存，避免重复）
                "mcp__database__query_sources",
                "mcp__database__query_agents",
                # 保存工具
                "mcp__database__save_source",
                "mcp__database__save_agent",
                "mcp__database__save_admin_tool",
                # 智能更新工具
                "mcp__database__increment_success",
                "mcp__database__add_fixes",
                # 外部 MCP 工具 - 用于搜索和查阅文档确认配置信息
                "mcp__web-search__search",
                "mcp__web-search-prime__webSearchPrime",
                "mcp__web-reader__webReader",
                "mcp__zread__search_doc",
                "mcp__zread__read_file",
            ],
            structured_output=get_save_library_schema(),
            include_external_mcps=True,
            max_turns=50  # save_library 阶段需要多次文件读取和工具调用
        )

        # 构建 fix_records 信息，传递给 save_library 阶段
        fix_info = ""
        if validation.fix_records:
            fix_info = "\n## 验证阶段修复记录\n\n这些是验证过程中发现并修复的问题，请保存到配置的 fixes_applied 字段中：\n\n"
            for i, fix in enumerate(validation.fix_records, 1):
                fix_info += f"### 修复 {i}\n"
                fix_info += f"- **问题**: {fix.issue}\n"
                if fix.solution:
                    fix_info += f"- **解决方案**: {fix.solution}\n"
                if fix.file_path:
                    fix_info += f"- **文件**: {fix.file_path}:{fix.line_number}\n"
                fix_info += "\n"

        # 获取 output_dir（从 build.result 或 resource_build context）
        output_dir = build.output_directory
        if not output_dir and self.workflow_context.resource_build:
            resource_build_dict = self.workflow_context.resource_build
            if isinstance(resource_build_dict, dict):
                output_dir = resource_build_dict.get("output_dir")

        prompt = f"""将验证成功的配置保存到数据库：

## 构建输出目录
{output_dir or build.output_directory or ''}
{fix_info}

## 【重要】代码输出目录路径
`output_directory_path`: {output_dir or build.output_directory or ''}

**保存配置时，请务必将此路径传入 `output_directory_path` 参数**，这样后续复用时可以直接参考已有代码。

## 智能保存策略

1. **先查询现有记录**：
   - 使用 `mcp__database__query_agents` 按名称查询智能体是否存在
   - 使用 `mcp__database__query_sources` 按名称查询信源是否存在

2. **根据存在情况选择操作**：
   - **如果已存在**：使用 `mcp__database__increment_success` 递增 success_count
   - **如果不存在**：使用 `mcp__database__save_source`/`mcp__database__save_agent` 保存，**务必传入 output_directory_path 参数**
   - **如果有新修复**：使用 `mcp__database__add_fixes` 追加修复记录

请读取生成的文件，并将以下配置保存到数据库：
1. 信源配置
2. 智能体配置
3. 管理工具配置（必须！每个信源都必须有对应的管理工具）
4. 智能体工具配置（如果有）

**如果 docker-compose.yml 中没有管理工具，请通过搜索获取管理工具信息：**
- 搜索 "{{信源名称}} admin tool docker"
- 搜索 "{{信源名称}} web interface"
- 使用 `mcp__web-reader__webReader` 阅读官方文档

你已启用结构化输出，工作流会自动验证并返回符合 JSON Schema 的结果。"""

        result = await self._execute_agent_with_structured_output(
            options=options,
            prompt=prompt,
            agent_name="librarian",
            stage=stage_name,
            schema=get_save_library_schema()
        )

        # 严格处理：结构化输出必须存在，否则抛出异常
        if result is None:
            error_msg = "保存到资源库失败：无法获取有效的结构化输出。智能体未返回符合 JSON Schema 的结果。"
            self.logger.log_error(error_msg)
            raise ValueError(error_msg)

        save_result = SaveLibraryResult(**result)

        self.logger.log_info(f"已保存 {len(save_result.items)} 个配置到数据库")

        # 保存原始结果（直接存储 dict，序列化在保存快照时处理）
        self.workflow_context.save_library = save_result.__dict__
        self.workflow_context.stages_completed.append(stage_name)

        self.logger.end_stage("success", {"saved": save_result.saved, "items": len(save_result.items)})
        return save_result

    def _create_agent_options(
        self,
        stage: str,
        system_prompt: str,
        allowed_tools: list[str],
        structured_output: Optional[dict] = None,
        cwd: Optional[str] = None,
        max_turns: int = 30,
        max_buffer_size: Optional[int] = None,
        include_external_mcps: bool = False
    ) -> ClaudeAgentOptions:
        """
        创建智能体配置选项

        Args:
            stage: 阶段名称
            system_prompt: 系统提示词
            allowed_tools: 允许使用的工具列表
            structured_output: 结构化输出 Schema
            cwd: 工作目录
            max_turns: 最大轮次
            include_external_mcps: 是否包含外部 MCP 服务器（从 .mcp.json 加载）
        """

        # 创建内置 MCP 服务器
        docker_server = create_docker_mcp_server()
        database_server = create_database_mcp_server()

        # 基础 MCP 服务器（内置的）
        mcp_servers = {
            "docker": docker_server,
            "database": database_server,
            "web-search": {
                "command": "npx",
                "args": ["-y", "open-websearch@latest"],
                "env": {
                    "MODE": "stdio",
                    "DEFAULT_SEARCH_ENGINE": "duckduckgo"
                }
            }
        }

        # 如果需要，加载外部 MCP 服务器
        if include_external_mcps:
            external_mcps = load_mcp_config()
            # 合并外部 MCP 服务器（优先级：外部 > 内置，同名的会被外部覆盖）
            for name, config in external_mcps.items():
                mcp_servers[name] = config

        options = ClaudeAgentOptions(
            env={
                "ANTHROPIC_BASE_URL": Config.ANTHROPIC_BASE_URL,
                "ANTHROPIC_AUTH_TOKEN": Config.ANTHROPIC_AUTH_TOKEN,
                "ANTHROPIC_API_KEY": Config.ANTHROPIC_API_KEY,
            },
            model=Config.AGENTFORGE_MODEL,
            system_prompt=system_prompt,
            mcp_servers=mcp_servers,
            allowed_tools=allowed_tools,
            permission_mode="bypassPermissions",
            max_turns=max_turns,
            setting_sources=["project"],
            cwd=cwd or str(Config.PROJECT_ROOT),
            **({"max_buffer_size": max_buffer_size} if max_buffer_size else {})
        )

        # 添加结构化输出
        if structured_output:
            options.output_format = {
                "type": "json_schema",
                "schema": structured_output
            }

        # 添加日志钩子
        if self.logger:
            hooks = self._create_logging_hooks()
            options.hooks = hooks

        return options

    def _create_logging_hooks(self) -> dict:
        """创建日志钩子 - 改进版，分离不同类型的输出"""

        # 用于跟踪当前会话/阶段的工具调用计数
        tool_call_counter = {"count": 0}
        text_block_counter = {"count": 0}

        async def pre_tool_hook(input_data: dict, tool_use_id: str, context):
            tool_name = input_data.get("tool_name", "unknown")
            tool_call_counter["count"] += 1
            self.logger.log_info(f"[工具调用 #{tool_call_counter['count']}] 开始: {tool_name}")
            self.logger.log_debug(f"  输入参数: {str(input_data.get('tool_input', {}))[:300]}...")
            return {}

        async def post_tool_hook(input_data: dict, tool_use_id: str, context):
            tool_name = input_data.get("tool_name", "unknown")
            tool_response = input_data.get("tool_response")
            self.logger.log_info(f"[工具调用 #{tool_call_counter['count']}] 完成: {tool_name}")

            # 记录工具响应
            if tool_response:
                response_str = str(tool_response)
                if len(response_str) > 500:
                    self.logger.log_debug(f"  响应: {response_str[:500]}...")
                else:
                    self.logger.log_debug(f"  响应: {response_str}")
            return {}

        return {
            "PreToolUse": [HookMatcher(hooks=[pre_tool_hook])],
            "PostToolUse": [HookMatcher(hooks=[post_tool_hook])]
        }

    async def _execute_agent_with_structured_output(
        self,
        options: ClaudeAgentOptions,
        prompt: str,
        agent_name: str,
        stage: str,
        schema: dict
    ) -> Optional[dict]:
        """
        执行智能体并获取结构化输出

        返回解析后的结构化数据，如果失败返回 None
        """
        structured_output = None
        result_subtype = None
        is_error = False

        # 收集所有类型的消息用于调试
        text_blocks = []
        tool_use_blocks = []
        all_messages = []

        async with ClaudeSDKClient(options=options) as client:
            await client.query(prompt)

            start_time = datetime.now()

            message_count = 0
            async for message in client.receive_response():
                message_count += 1
                message_type = type(message).__name__

                # 详细记录消息类型和属性
                self.logger.log_debug(f"[{agent_name}] 收到消息 #{message_count}: {message_type}")

                all_messages.append({
                    "type": message_type,
                    "subtype": getattr(message, 'subtype', None),
                    "is_error": getattr(message, 'is_error', False)
                })

                if isinstance(message, AssistantMessage):
                    self.logger.log_debug(f"[{agent_name}] AssistantMessage - {len(message.content)} 个内容块")
                    for block_idx, block in enumerate(message.content):
                        block_type = type(block).__name__
                        if isinstance(block, TextBlock):
                            text_blocks.append(block.text)
                            # 全量记录每个文本块（记录到原始输出文件）
                            self.logger.log_raw_output(
                                f"{stage}_textblock_{len(text_blocks)}",
                                block.text,
                                f"{agent_name}_TextBlock"
                            )
                            self.logger.log_debug(f"[{agent_name}]   [{block_idx}] TextBlock: {len(block.text)} 字符")
                        elif block_type == "ToolUseBlock":
                            tool_name = getattr(block, 'name', 'unknown')
                            tool_input = getattr(block, 'input', {})
                            # 保存完整的 tool_input（不截断），以便后续提取
                            tool_use_blocks.append({
                                "name": tool_name,
                                "input": tool_input  # 保存完整的 input
                            })
                            self.logger.log_debug(f"[{agent_name}]   [{block_idx}] ToolUseBlock: {tool_name}")
                            self.logger.log_raw_output(
                                f"{stage}_tooluse_{tool_name}",
                                str(tool_input),
                                f"{agent_name}_ToolInput"
                            )

                # 检查 ResultMessage 的详细信息
                if isinstance(message, ResultMessage):
                    result_subtype = getattr(message, 'subtype', None)
                    is_error = getattr(message, 'is_error', False)

                    # 详细记录 ResultMessage 的所有属性
                    self.logger.log_debug(
                        f"[{agent_name}] ResultMessage - "
                        f"subtype={result_subtype}, "
                        f"is_error={is_error}, "
                        f"has_structured_output={hasattr(message, 'structured_output')}"
                    )

                    if hasattr(message, 'structured_output') and message.structured_output:
                        structured_output = message.structured_output
                        self.logger.log_info(f"[{agent_name}] 获取到结构化输出")
                        # 记录完整的结构化输出到原始文件
                        self.logger.log_raw_output(
                            f"{stage}_structured_output",
                            str(structured_output),
                            f"{agent_name}_StructuredOutput"
                        )
                    else:
                        self.logger.log_warning(
                            f"[{agent_name}] ResultMessage 没有结构化输出 "
                            f"(subtype={result_subtype}, is_error={is_error})"
                        )

            # 计算耗时
            duration_ms = int((datetime.now() - start_time).total_seconds() * 1000)

            # 汇总所有文本内容
            full_text_output = "\n".join(text_blocks)

            # 记录 LLM 调用 - 全量记录
            self.logger.log_llm_call(
                agent_name=agent_name,
                input_prompt=prompt,
                output_response=full_text_output if full_text_output else str(structured_output),
                model=options.model,
                duration_ms=duration_ms
            )

            # 记录消息统计
            self.logger.log_debug(
                f"[{agent_name}] 总计收到 {message_count} 条消息, "
                f"{len(text_blocks)} 个文本块, "
                f"{len(tool_use_blocks)} 个工具调用"
            )

        # 详细记录结构化输出失败的原因（使用 DEBUG 级别，这些是诊断信息而非错误）
        if structured_output is None:
            # 只记录一条 WARNING 说明结构化输出未获取到
            self.logger.log_warning(f"[{agent_name}] 未获取到结构化输出 (subtype={result_subtype})")

            # 尝试从 tool_use_blocks 中提取 StructuredOutput 工具的输入
            # 这处理了智能体调用了 StructuredOutput 工具但由于 max_turns 限制被截断的情况
            for tool in reversed(tool_use_blocks):  # 从后往前找，找到最后的 StructuredOutput 调用
                if tool['name'] == 'StructuredOutput':
                    try:
                        extracted_output = tool['input']  # 这里是完整的 dict，不是字符串
                        self.logger.log_info(f"[{agent_name}] 从工具调用中提取到结构化输出")
                        self.logger.log_debug(f"[{agent_name}] 提取的输出: {str(extracted_output)[:200]}...")
                        structured_output = extracted_output
                        break
                    except Exception as e:
                        self.logger.log_debug(f"[{agent_name}] 提取结构化输出失败: {e}")

            # 如果仍然没有结构化输出，记录详细诊断信息
            if structured_output is None:
                # 详细诊断信息使用 DEBUG 级别
                self.logger.log_debug(f"[{agent_name}] ========== 结构化输出诊断 ==========")
                self.logger.log_debug(f"[{agent_name}] result_subtype: {result_subtype}")
                self.logger.log_debug(f"[{agent_name}] is_error: {is_error}")
                self.logger.log_debug(f"[{agent_name}] text_blocks 数量: {len(text_blocks)}")
                self.logger.log_debug(f"[{agent_name}] tool_use_blocks 数量: {len(tool_use_blocks)}")

                # 记录所有收到的消息类型
                self.logger.log_debug(f"[{agent_name}] 收到的消息序列:")
                for i, msg in enumerate(all_messages):
                    self.logger.log_debug(f"  [{i}] {msg['type']} (subtype={msg['subtype']}, is_error={msg['is_error']})")

                # 记录完整的文本输出（用于分析智能体是否输出了额外内容）
                if full_text_output:
                    self.logger.log_debug(f"[{agent_name}] 智能体输出的文本内容:")
                    self.logger.log_debug(f"{full_text_output}")
                else:
                    self.logger.log_debug(f"[{agent_name}] 智能体没有输出任何文本内容")

                # 记录工具调用
                if tool_use_blocks:
                    self.logger.log_debug(f"[{agent_name}] 调用的工具:")
                    for tool in tool_use_blocks:
                        self.logger.log_debug(f"  - {tool['name']}: {str(tool['input'])[:200]}...")

                # 根据错误类型给出建议
                if result_subtype == "error_max_structured_output_retries":
                    self.logger.log_debug(f"[{agent_name}] 失败原因: 达到最大重试次数，SDK 无法生成符合 Schema 的结构化输出")
                    self.logger.log_debug(f"[{agent_name}] 可能原因:")
                    self.logger.log_debug(f"  1. 智能体在完成工具调用后添加了额外的文本输出")
                    self.logger.log_debug(f"  2. Schema 定义与工具返回的数据结构不匹配")
                    self.logger.log_debug(f"  3. 提示词没有明确禁止智能体输出额外文本")
                elif is_error:
                    self.logger.log_debug(f"[{agent_name}] 失败原因: 消息标记为错误状态")
                else:
                    self.logger.log_debug(f"[{agent_name}] 失败原因: 未返回 structured_output 字段")

                self.logger.log_debug(f"[{agent_name}] ========== 诊断结束 ==========")

        # 返回结构化输出（如果SDK没有返回，返回None）
        return structured_output

    async def _execute_agent(
        self,
        options: ClaudeAgentOptions,
        prompt: str,
        agent_name: str,
        stage: str
    ) -> str:
        """执行智能体（不需要结构化输出的版本）"""
        result_text = ""
        text_blocks = []
        tool_use_blocks = []
        all_messages = []

        async with ClaudeSDKClient(options=options) as client:
            await client.query(prompt)

            start_time = datetime.now()

            message_count = 0
            async for message in client.receive_response():
                message_count += 1
                message_type = type(message).__name__

                # 详细记录消息类型
                self.logger.log_debug(f"[{agent_name}] 收到消息 #{message_count}: {message_type}")

                all_messages.append({
                    "type": message_type,
                    "subtype": getattr(message, 'subtype', None),
                    "is_error": getattr(message, 'is_error', False)
                })

                if isinstance(message, AssistantMessage):
                    self.logger.log_debug(f"[{agent_name}] AssistantMessage - {len(message.content)} 个内容块")
                    for block_idx, block in enumerate(message.content):
                        block_type = type(block).__name__
                        if isinstance(block, TextBlock):
                            text_blocks.append(block.text)
                            # 全量记录每个文本块
                            self.logger.log_raw_output(
                                f"{stage}_textblock_{len(text_blocks)}",
                                block.text,
                                f"{agent_name}_TextBlock"
                            )
                            self.logger.log_debug(f"[{agent_name}]   [{block_idx}] TextBlock: {len(block.text)} 字符")
                        elif block_type == "ToolUseBlock":
                            tool_name = getattr(block, 'name', 'unknown')
                            tool_input = getattr(block, 'input', {})
                            tool_use_blocks.append({
                                "name": tool_name,
                                "input": str(tool_input)[:500]
                            })
                            self.logger.log_debug(f"[{agent_name}]   [{block_idx}] ToolUseBlock: {tool_name}")
                            self.logger.log_raw_output(
                                f"{stage}_tooluse_{tool_name}",
                                str(tool_input),
                                f"{agent_name}_ToolInput"
                            )

                # 检查 ResultMessage
                if isinstance(message, ResultMessage):
                    result_subtype = getattr(message, 'subtype', None)
                    is_error = getattr(message, 'is_error', False)
                    self.logger.log_debug(
                        f"[{agent_name}] ResultMessage - subtype={result_subtype}, is_error={is_error}"
                    )

            # 计算耗时
            duration_ms = int((datetime.now() - start_time).total_seconds() * 1000)

            # 汇总所有文本内容
            result_text = "\n".join(text_blocks)

            # 记录 LLM 调用 - 全量记录
            self.logger.log_llm_call(
                agent_name=agent_name,
                input_prompt=prompt,
                output_response=result_text if result_text else "(无文本输出)",
                model=options.model,
                duration_ms=duration_ms
            )

            # 记录消息统计
            self.logger.log_debug(
                f"[{agent_name}] 总计收到 {message_count} 条消息, "
                f"{len(text_blocks)} 个文本块, "
                f"{len(tool_use_blocks)} 个工具调用"
            )

        return result_text
