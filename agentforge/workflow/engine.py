"""
AgentForge 五阶段工作流引擎
使用 Claude Agent SDK 实现自动化智能体部署
"""

import asyncio
import uuid
import json
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Optional

from claude_agent_sdk import (
    ClaudeSDKClient,
    ClaudeAgentOptions,
    AssistantMessage,
    TextBlock,
    ResultMessage,
)

from agentforge import Config
from agentforge.database.models import (
    WorkflowContext, IntentAnalysisResult, ResourceCheckResult,
    BuildResult, ValidationResult, SaveLibraryResult
)
from agentforge.utils.logger import WorkflowLogger
from agentforge.mcp_servers import create_docker_mcp_server, create_database_mcp_server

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

    def __init__(self, validation_mode: str = "auto"):
        """
        初始化工作流引擎

        Args:
            validation_mode: 验证模式，"auto" 自动验证，"manual" 手动验证
        """
        self.validation_mode = validation_mode
        self.logger: Optional[WorkflowLogger] = None
        self.workflow_context: Optional[WorkflowContext] = None

    async def run(self, user_input: str) -> WorkflowContext:
        """运行完整工作流"""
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

        return self.workflow_context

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

        # 保存原始结果
        self.workflow_context.intent_analysis = safe_json_dumps(intent_result.__dict__, ensure_ascii=False)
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
                "mcp__web-search__search"
            ],
            structured_output=get_resource_check_schema()
        )

        prompt = f"""根据以下意图分析结果，查找合适的资源配置：

意图分析结果：
{json.dumps(intent.__dict__, ensure_ascii=False, indent=2)}

请执行以下任务：
1. 查询数据库，寻找历史上成功的配置
2. 如果数据库没有结果，使用网络搜索查找最佳实践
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
        self.logger.log_info(
            f"资源检查完成: {len(resource_result.sources)} 个信源, "
            f"{len(resource_result.admin_tools)} 个管理工具"
        )

        # 保存原始结果
        self.workflow_context.resource_check = safe_json_dumps(resource_result.__dict__, ensure_ascii=False)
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

        options = self._create_agent_options(
            stage=stage_name,
            system_prompt=RESOURCE_BUILD_SYSTEM_PROMPT,
            allowed_tools=[
                "Read", "Write", "Edit", "Grep", "Glob", "Bash", "TodoWrite",
                "mcp__web-search__search"
            ],
            cwd=str(output_dir)
        )

        prompt = f"""根据以下信息生成智能体部署文件：

## 意图分析
{json.dumps(intent.__dict__, ensure_ascii=False, indent=2)}

## 资源配置
{json.dumps(resources.__dict__, ensure_ascii=False, indent=2)}

## 输出目录
{output_dir}

请执行：
1. 使用 TodoWrite 创建任务列表
2. 生成 docker-compose.yml
3. 为每个信源生成 Dockerfile（如果需要）
4. 生成智能体代码（FastAPI + LangChain/OpenHands）
5. 生成 requirements.txt
6. 生成 DEPLOYMENT.md 部署指导文档（见下方模板）

## 重要提示
- 使用 Docker Compose v2 格式: `docker compose up -d`（无 -）
- 智能体需要提供 HTTP API 接口: POST /api/chat
- 请求格式: {{"payload": "用户输入"}}
- 响应格式: {{"response": "...", "metadata": {{}}}}
- 端口配置：直接使用常用端口（Redis: 6379, MySQL: 3306, PostgreSQL: 5432, MongoDB: 27017, Agent: 8000）

## DEPLOYMENT.md 模板要求

在生成 docker-compose.yml 后，请根据实际生成的服务创建 DEPLOYMENT.md 文件，内容应包括：

1. **项目概述**：简要描述这个智能体的用途
2. **服务列表**：列出 docker-compose.yml 中的所有服务
3. **快速启动**：
   - 配置环境变量的说明
   - 启动命令：`docker compose up -d`
4. **智能体 API 使用**：
   - 端点地址：http://localhost:8000/api/chat
   - 请求示例
5. **管理工具访问**：
   - 根据实际生成的管理工具，列出访问地址和登录信息
6. **常用操作**：
   - 查看日志：`docker compose logs -f`
   - 停止服务：`docker compose down -v`
7. **故障排查**：常见问题和解决方案

请确保 DEPLOYMENT.md 中的信息与实际生成的 docker-compose.yml 一致。"""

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
                    "mcp__web-search__search"
                ],
                max_turns=25,
                cwd=str(Path(compose_file).parent)
            )

            previous_issues = "\n".join([f"- {fix.issue}" for fix in fix_records])
            previous_results = "\n".join([f"- {result}" for result in test_results])

            prompt = f"""请验证以下智能体部署：

## Docker Compose 文件
{compose_file}

## 验证任务
1. 启动容器: cd {Path(compose_file).parent} && docker compose up -d
2. 等待容器健康检查通过（最多等待 60 秒）
3. 使用 curl 测试智能体 API
4. 检查容器日志确认服务正常运行
5. 如果测试失败，分析问题并修复代码
6. 验证完成后清理容器: docker compose down -v

## 测试请求示例
```bash
curl -X POST http://localhost:8000/api/chat \\
  -H "Content-Type: application/json" \\
  -d '{{
    "payload": "你好，请介绍一下你自己"
  }}'
```

{f'## 之前尝试中发现的问题\\n{previous_issues}\\n\\n## 之前的测试结果\\n{previous_results}\\n\\n## 本次尝试\\n这是第 {attempt} 次尝试，请分析之前的问题并修复。' if attempt > 1 else ''}

## 重要：最终报告格式

完成任务后，请按以下格式提供报告：

===验证报告===
验证状态: [成功/失败]
智能体测试输入: [你发送给智能体的测试输入内容]
智能体测试输出: [智能体返回的原始响应内容]
容器日志: [相关容器日志，如有错误]
修复的问题: [本次尝试中修复的问题]
===报告结束===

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
            parsed_logs = None
            fixed_issues = []

            # 检查是否包含成功标志
            if "验证状态: 成功" in result_text or "验证成功" in result_text or "测试通过" in result_text:
                validation_success = True

            # 尝试提取智能体测试输入
            if "智能体测试输入:" in result_text:
                idx = result_text.find("智能体测试输入:")
                remaining = result_text[idx + 7:]
                # 提取到下一个标记或行尾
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
                    # 尝试提取更多行
                    output_lines = []
                    for line in lines[1:]:
                        if line.strip() and (line.startswith('智能体测试输出:') or line.startswith('容器日志:') or line.startswith('修复的问题:') or line.startswith('===')):
                            break
                        output_lines.append(line)
                    parsed_output = '\n'.join(output_lines).strip() if output_lines else ""

            # 尝试提取容器日志
            if "容器日志:" in result_text:
                idx = result_text.find("容器日志:")
                remaining = result_text[idx + 5:]
                lines = remaining.split('\n')
                for i, line in enumerate(lines[1:], 1):
                    if line.strip() and not line.startswith(' ') and not line.startswith('\t') and not line.startswith('修复的问题:') and not line.startswith('==='):
                        break
                log_lines = []
                for line in lines[1:]:
                    if line.strip() and (line.startswith('修复的问题:') or line.startswith('===')):
                        break
                    log_lines.append(line)
                parsed_logs = '\n'.join(log_lines).strip() if log_lines else ""

            # 尝试提取修复的问题
            if "修复的问题:" in result_text:
                idx = result_text.find("修复的问题:")
                remaining = result_text[idx + 5:]
                lines = remaining.split('\n')
                issue_lines = []
                for line in lines[1:]:
                    if line.strip() and (line.startswith('===') or line.startswith('验证状态:')):
                        break
                    issue_lines.append(line)
                fixed_issues = [line.strip() for line in issue_lines if line.strip()]

            # 更新记录
            if parsed_input:
                agent_test_input = parsed_input
                self.logger.log_info(f"智能体测试输入: {agent_test_input[:500]}")
            if parsed_output:
                agent_test_output = parsed_output
                self.logger.log_info(f"智能体测试输出: {agent_test_output[:500]}")

            if fixed_issues:
                # 将字符串转换为 FixRecord 对象
                from agentforge.database.models import FixRecord
                for issue_str in fixed_issues:
                    fix_records.append(FixRecord(issue=issue_str, solution=""))
                self.logger.log_info(f"修复的问题: {fixed_issues}")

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
                    agent_test_input, agent_test_output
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

        # 保存原始结果
        self.workflow_context.validation = safe_json_dumps(validation_result.__dict__, ensure_ascii=False)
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
        agent_test_output: Optional[str] = None
    ) -> str:
        """创建验证失败总结，用于人工处理"""
        summary = f"""========================================
验证失败总结
========================================

总尝试次数: {attempts}

已尝试修复的问题:
"""
        if fix_records:
            for fix in fix_records:
                summary += f"  - {fix.issue}\n"
        else:
            summary += "  (无)\n"

        summary += "\n测试结果:\n"
        if test_results:
            for result in test_results:
                summary += f"  - {result}\n"
        else:
            summary += "  (无)\n"

        if agent_test_input:
            summary += f"\n智能体测试输入:\n  {agent_test_input}\n"

        if agent_test_output:
            summary += f"\n智能体测试输出:\n  {agent_test_output}\n"

        if last_result.container_logs:
            summary += f"\n容器日志:\n{last_result.container_logs[:500]}...\n"

        summary += "\n建议的人工处理步骤:\n"
        summary += "  1. 检查生成的代码文件\n"
        summary += "  2. 手动运行 docker compose up -d\n"
        summary += "  3. 查看容器日志: docker compose logs\n"
        summary += "  4. 根据错误信息修改代码\n"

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
                "mcp__database__save_source",
                "mcp__database__save_agent",
                "mcp__database__save_admin_tool",
                "mcp__database__save_agent_tool"
            ],
            structured_output=get_save_library_schema()
        )

        prompt = f"""将验证成功的配置保存到数据库：

## 构建输出目录
{build.output_directory}

请读取生成的文件，并将以下配置保存到数据库：
1. 信源配置
2. 智能体配置
3. 管理工具配置（必须！每个信源都必须有对应的管理工具）
4. 智能体工具配置（如果有）

**【重要】如果 docker-compose.yml 中没有管理工具，你必须根据信源类型补充管理工具配置！**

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

        # 验证保存结果
        if not save_result.saved:
            error_msg = f"保存到资源库失败：saved=false。智能体报告保存失败。"
            self.logger.log_error(error_msg)
            raise ValueError(error_msg)

        self.logger.log_info(f"已保存 {len(save_result.items)} 个配置到数据库")

        # 保存原始结果 - 使用 safe_json_dumps 处理 datetime
        self.workflow_context.save_library = safe_json_dumps(save_result.__dict__, ensure_ascii=False)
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
        max_turns: int = 10
    ) -> ClaudeAgentOptions:
        """创建智能体配置选项"""

        # 创建 MCP 服务器
        docker_server = create_docker_mcp_server()
        database_server = create_database_mcp_server()

        options = ClaudeAgentOptions(
            env={
                "ANTHROPIC_BASE_URL": Config.ANTHROPIC_BASE_URL,
                "ANTHROPIC_AUTH_TOKEN": Config.ANTHROPIC_AUTH_TOKEN,
                "ANTHROPIC_API_KEY": Config.ANTHROPIC_API_KEY,
            },
            model=Config.AGENTFORGE_MODEL,
            system_prompt=system_prompt,
            mcp_servers={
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
            },
            allowed_tools=allowed_tools,
            permission_mode="bypassPermissions",
            max_turns=max_turns,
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
            "PreToolUse": [{"hooks": [pre_tool_hook]}],
            "PostToolUse": [{"hooks": [post_tool_hook]}]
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

        # 详细记录结构化输出失败的原因
        if structured_output is None:
            self.logger.log_error(f"[{agent_name}] ========== 结构化输出失败诊断 ==========")
            self.logger.log_error(f"[{agent_name}] result_subtype: {result_subtype}")
            self.logger.log_error(f"[{agent_name}] is_error: {is_error}")
            self.logger.log_error(f"[{agent_name}] text_blocks 数量: {len(text_blocks)}")
            self.logger.log_error(f"[{agent_name}] tool_use_blocks 数量: {len(tool_use_blocks)}")

            # 记录所有收到的消息类型
            self.logger.log_error(f"[{agent_name}] 收到的消息序列:")
            for i, msg in enumerate(all_messages):
                self.logger.log_error(f"  [{i}] {msg['type']} (subtype={msg['subtype']}, is_error={msg['is_error']})")

            # 记录完整的文本输出（用于分析智能体是否输出了额外内容）
            if full_text_output:
                self.logger.log_error(f"[{agent_name}] 智能体输出的文本内容:")
                self.logger.log_error(f"{full_text_output}")
            else:
                self.logger.log_error(f"[{agent_name}] 智能体没有输出任何文本内容")

            # 记录工具调用
            if tool_use_blocks:
                self.logger.log_error(f"[{agent_name}] 调用的工具:")
                for tool in tool_use_blocks:
                    self.logger.log_error(f"  - {tool['name']}: {tool['input']}")

            # 根据错误类型给出建议
            if result_subtype == "error_max_structured_output_retries":
                self.logger.log_error(f"[{agent_name}] 失败原因: 达到最大重试次数，SDK 无法生成符合 Schema 的结构化输出")
                self.logger.log_error(f"[{agent_name}] 可能原因:")
                self.logger.log_error(f"  1. 智能体在完成工具调用后添加了额外的文本输出")
                self.logger.log_error(f"  2. Schema 定义与工具返回的数据结构不匹配")
                self.logger.log_error(f"  3. 提示词没有明确禁止智能体输出额外文本")
            elif is_error:
                self.logger.log_error(f"[{agent_name}] 失败原因: 消息标记为错误状态")
            else:
                self.logger.log_error(f"[{agent_name}] 失败原因: 未返回 structured_output 字段")

            self.logger.log_error(f"[{agent_name}] ========== 诊断结束 ==========")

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
