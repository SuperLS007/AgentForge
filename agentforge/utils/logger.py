"""
AgentForge 日志系统
记录全链路执行日志，包括各阶段的小智能体输入输出
"""

import json
import logging
import sys
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Optional
from contextlib import contextmanager
from dataclasses import dataclass, field, asdict

from agentforge import Config


# ================================
# 日志数据结构
# ================================

@dataclass
class LLMCall:
    """LLM 调用记录"""
    timestamp: str
    stage: str
    agent_name: str
    input_prompt: str
    input_tokens: Optional[int] = None
    output_response: str = ""
    output_tokens: Optional[int] = None
    model: str = ""
    duration_ms: Optional[int] = None
    error: Optional[str] = None


@dataclass
class ToolCall:
    """工具调用记录"""
    timestamp: str
    stage: str
    tool_name: str
    arguments: Dict[str, Any]
    result: Any
    duration_ms: Optional[int] = None
    error: Optional[str] = None


@dataclass
class StageLog:
    """阶段日志"""
    stage_name: str
    workflow_id: str
    started_at: str
    completed_at: Optional[str] = None
    status: str = "running"  # running, success, failed
    input_data: Dict[str, Any] = field(default_factory=dict)
    output_data: Dict[str, Any] = field(default_factory=dict)
    llm_calls: list[LLMCall] = field(default_factory=list)
    tool_calls: list[ToolCall] = field(default_factory=list)
    error_message: Optional[str] = None


@dataclass
class WorkflowLog:
    """工作流日志"""
    workflow_id: str
    user_input: str
    started_at: str
    completed_at: Optional[str] = None
    status: str = "running"
    stages: list[StageLog] = field(default_factory=list)
    final_result: Dict[str, Any] = field(default_factory=dict)


# ================================
# 日志管理器
# ================================

class WorkflowLogger:
    """工作流日志管理器"""

    def __init__(self, workflow_id: str, log_dir: Optional[Path] = None):
        self.workflow_id = workflow_id
        self.log_dir = log_dir or Config.LOGS_DIR
        self.log_dir.mkdir(parents=True, exist_ok=True)

        # 为每次运行创建独立的子文件夹（与 output 目录结构一致）
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        self.session_dir = self.log_dir / f"wf_{timestamp}_{workflow_id[:8]}"
        self.session_dir.mkdir(parents=True, exist_ok=True)

        # 工作流日志文件
        self.log_file = self.session_dir / "workflow.jsonl"
        self.raw_file = self.session_dir / "raw_output.txt"  # 原始输出文件

        # 标准日志记录器
        self.logger = self._setup_logger()

        # 工作流日志
        self.workflow_log = WorkflowLog(
            workflow_id=workflow_id,
            user_input="",
            started_at=datetime.now().isoformat()
        )

        # 当前阶段
        self.current_stage: Optional[StageLog] = None

    def _setup_logger(self) -> logging.Logger:
        """设置标准日志记录器"""
        logger = logging.getLogger(f"agentforge.{self.workflow_id}")
        logger.setLevel(getattr(logging, Config.LOG_LEVEL))

        # 避免重复添加处理器
        if not logger.handlers:
            # 控制台处理器
            console_handler = logging.StreamHandler(sys.stdout)
            console_handler.setLevel(logging.INFO)
            formatter = logging.Formatter(
                '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
                datefmt='%Y-%m-%d %H:%M:%S'
            )
            console_handler.setFormatter(formatter)
            logger.addHandler(console_handler)

            # 文件处理器 - 保存到 session 目录
            file_handler = logging.FileHandler(
                self.session_dir / "workflow.log",
                encoding='utf-8'
            )
            file_handler.setLevel(logging.DEBUG)
            file_handler.setFormatter(formatter)
            logger.addHandler(file_handler)

        return logger

    def start_workflow(self, user_input: str):
        """开始工作流"""
        self.workflow_log.user_input = user_input
        self.logger.info(f"工作流开始: {self.workflow_id}")
        self.logger.info(f"用户输入: {user_input}")
        self._write_log_entry({
            "type": "workflow_start",
            "workflow_id": self.workflow_id,
            "user_input": user_input,
            "timestamp": datetime.now().isoformat()
        })

    def end_workflow(self, status: str, result: Dict[str, Any]):
        """结束工作流"""
        self.workflow_log.completed_at = datetime.now().isoformat()
        self.workflow_log.status = status
        self.workflow_log.final_result = result

        self.logger.info(f"工作流结束: {self.workflow_id} - 状态: {status}")
        self._write_log_entry({
            "type": "workflow_end",
            "workflow_id": self.workflow_id,
            "status": status,
            "result": result,
            "timestamp": datetime.now().isoformat()
        })

        # 保存完整日志
        self._save_full_log()

    def start_stage(self, stage_name: str, input_data: Dict[str, Any]):
        """开始阶段"""
        self.current_stage = StageLog(
            stage_name=stage_name,
            workflow_id=self.workflow_id,
            started_at=datetime.now().isoformat(),
            input_data=input_data
        )

        self.logger.info(f"阶段开始: {stage_name}")
        self._write_log_entry({
            "type": "stage_start",
            "workflow_id": self.workflow_id,
            "stage": stage_name,
            "input_data": input_data,
            "timestamp": datetime.now().isoformat()
        })

    def end_stage(self, status: str, output_data: Dict[str, Any], error: Optional[str] = None):
        """结束阶段"""
        if self.current_stage:
            self.current_stage.completed_at = datetime.now().isoformat()
            self.current_stage.status = status
            self.current_stage.output_data = output_data
            if error:
                self.current_stage.error_message = error

            self.workflow_log.stages.append(self.current_stage)

        self.logger.info(f"阶段结束: {self.current_stage.stage_name if self.current_stage else ''} - 状态: {status}")
        self._write_log_entry({
            "type": "stage_end",
            "workflow_id": self.workflow_id,
            "stage": self.current_stage.stage_name if self.current_stage else '',
            "status": status,
            "output_data": output_data,
            "error": error,
            "timestamp": datetime.now().isoformat()
        })

        self.current_stage = None

    def log_llm_call(
        self,
        agent_name: str,
        input_prompt: str,
        output_response: str,
        model: str = "",
        input_tokens: Optional[int] = None,
        output_tokens: Optional[int] = None,
        duration_ms: Optional[int] = None,
        error: Optional[str] = None
    ):
        """记录 LLM 调用"""
        stage = self.current_stage.stage_name if self.current_stage else "unknown"

        llm_call = LLMCall(
            timestamp=datetime.now().isoformat(),
            stage=stage,
            agent_name=agent_name,
            input_prompt=input_prompt,
            input_tokens=input_tokens,
            output_response=output_response,
            output_tokens=output_tokens,
            model=model,
            duration_ms=duration_ms,
            error=error
        )

        if self.current_stage:
            self.current_stage.llm_calls.append(llm_call)

        # 写入日志条目
        log_entry = {
            "type": "llm_call",
            "workflow_id": self.workflow_id,
            "stage": stage,
            "agent_name": agent_name,
            "model": model,
            "input": input_prompt,
            "output": output_response,
            "input_tokens": input_tokens,
            "output_tokens": output_tokens,
            "duration_ms": duration_ms,
            "error": error,
            "timestamp": llm_call.timestamp
        }

        self.logger.debug(f"LLM 调用: {agent_name} - 输入 tokens: {input_tokens}, 输出 tokens: {output_tokens}")
        self._write_log_entry(log_entry)

    def log_tool_call(
        self,
        tool_name: str,
        arguments: Dict[str, Any],
        result: Any,
        duration_ms: Optional[int] = None,
        error: Optional[str] = None
    ):
        """记录工具调用"""
        stage = self.current_stage.stage_name if self.current_stage else "unknown"

        tool_call = ToolCall(
            timestamp=datetime.now().isoformat(),
            stage=stage,
            tool_name=tool_name,
            arguments=arguments,
            result=str(result)[:1000],  # 限制结果长度
            duration_ms=duration_ms,
            error=error
        )

        if self.current_stage:
            self.current_stage.tool_calls.append(tool_call)

        log_entry = {
            "type": "tool_call",
            "workflow_id": self.workflow_id,
            "stage": stage,
            "tool_name": tool_name,
            "arguments": arguments,
            "result": str(result)[:1000],
            "duration_ms": duration_ms,
            "error": error,
            "timestamp": tool_call.timestamp
        }

        self.logger.debug(f"工具调用: {tool_name}")
        self._write_log_entry(log_entry)

    def log_info(self, message: str):
        """记录信息"""
        self.logger.info(message)

    def log_debug(self, message: str):
        """记录调试信息"""
        self.logger.debug(message)

    def log_warning(self, message: str):
        """记录警告"""
        self.logger.warning(message)

    def log_error(self, message: str, exc_info: bool = False):
        """记录错误"""
        self.logger.error(message, exc_info=exc_info)

    def log_raw_output(self, stage: str, content: str, label: str = "output"):
        """记录原始输出到文件（用于调试）"""
        try:
            timestamp = datetime.now().isoformat()
            # 改进格式：按阶段组织，使用更清晰的分隔符
            separator = "=" * 80
            entry = f"\n{separator}\n[{timestamp}] 阶段: {stage} | 类型: {label}\n{separator}\n{content}\n{separator}\n\n"
            with open(self.raw_file, 'a', encoding='utf-8') as f:
                f.write(entry)
        except Exception as e:
            print(f"写入原始输出失败: {e}", file=sys.stderr)

    def format_raw_output_by_stage(self) -> str:
        """
        生成按阶段组织的原始输出摘要

        Returns:
            格式化的阶段输出摘要
        """
        lines = []
        lines.append("\n" + "=" * 80)
        lines.append("工作流原始输出摘要（按阶段组织）")
        lines.append("=" * 80)

        for stage in self.workflow_log.stages:
            lines.append(f"\n{'─' * 80}")
            lines.append(f"阶段: {stage.stage_name}")
            lines.append(f"状态: {stage.status}")
            lines.append(f"时间: {stage.started_at} → {stage.completed_at or '进行中'}")
            lines.append("─" * 80)

            # LLM 调用摘要
            if stage.llm_calls:
                lines.append(f"\n  LLM 调用 ({len(stage.llm_calls)} 次):")
                for i, call in enumerate(stage.llm_calls, 1):
                    lines.append(f"    [{i}] {call.agent_name} | 模型: {call.model}")
                    if call.duration_ms:
                        lines.append(f"        耗时: {call.duration_ms}ms")

            # 工具调用摘要
            if stage.tool_calls:
                lines.append(f"\n  工具调用 ({len(stage.tool_calls)} 次):")
                # 按工具名称分组
                tool_counts = {}
                for tc in stage.tool_calls:
                    tool_counts[tc.tool_name] = tool_counts.get(tc.tool_name, 0) + 1
                for tool_name, count in sorted(tool_counts.items(), key=lambda x: -x[1]):
                    lines.append(f"    - {tool_name}: {count} 次")

        lines.append("\n" + "=" * 80 + "\n")

        return "\n".join(lines)

    def _write_log_entry(self, entry: Dict[str, Any]):
        """写入日志条目到 JSONL 文件"""
        try:
            with open(self.log_file, 'a', encoding='utf-8') as f:
                f.write(json.dumps(entry, ensure_ascii=False) + '\n')
        except Exception as e:
            print(f"写入日志失败: {e}", file=sys.stderr)

    def _save_full_log(self):
        """保存完整工作流日志"""
        full_log_file = self.session_dir / "workflow_full.json"
        try:
            with open(full_log_file, 'w', encoding='utf-8') as f:
                json.dump(asdict(self.workflow_log), f, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f"保存完整日志失败: {e}", file=sys.stderr)

    def get_stage_logs(self, stage_name: str) -> Optional[StageLog]:
        """获取指定阶段的日志"""
        for stage in self.workflow_log.stages:
            if stage.stage_name == stage_name:
                return stage
        return None

    def get_llm_calls(self, stage: Optional[str] = None) -> list[LLMCall]:
        """获取 LLM 调用记录"""
        if stage:
            stage_log = self.get_stage_logs(stage)
            return stage_log.llm_calls if stage_log else []

        calls = []
        for s in self.workflow_log.stages:
            calls.extend(s.llm_calls)
        return calls

    def get_tool_calls(self, stage: Optional[str] = None) -> list[ToolCall]:
        """获取工具调用记录"""
        if stage:
            stage_log = self.get_stage_logs(stage)
            return stage_log.tool_calls if stage_log else []

        calls = []
        for s in self.workflow_log.stages:
            calls.extend(s.tool_calls)
        return calls


# ================================
# 日志钩子
# ================================

def create_logging_hook(logger: WorkflowLogger):
    """创建用于 Claude SDK 的日志钩子"""

    async def pre_tool_hook(input_data: dict, tool_use_id: str, context):
        """工具调用前钩子"""
        logger.log_tool_call(
            tool_name=input_data.get("tool_name", "unknown"),
            arguments=input_data.get("tool_input", {}),
            result=None
        )
        return {}

    async def post_tool_hook(input_data: dict, tool_use_id: str, context):
        """工具调用后钩子"""
        logger.log_tool_call(
            tool_name=input_data.get("tool_name", "unknown"),
            arguments=input_data.get("tool_input", {}),
            result=input_data.get("tool_response"),
            error=None
        )
        return {}

    return {
        "PreToolUse": [{"hooks": [pre_tool_hook]}],
        "PostToolUse": [{"hooks": [post_tool_hook]}]
    }


# ================================
# 日志查询工具
# ================================

class LogQuery:
    """日志查询工具"""

    @staticmethod
    def list_workflows(log_dir: Optional[Path] = None) -> list[Dict[str, Any]]:
        """列出所有工作流日志"""
        log_dir = log_dir or Config.LOGS_DIR
        workflows = []

        # 遍历 wf_* 子目录
        for session_dir in sorted(log_dir.glob("wf_*"), reverse=True):
            try:
                jsonl_file = session_dir / "workflow.jsonl"
                if jsonl_file.exists():
                    # 读取第一条记录获取工作流信息
                    with open(jsonl_file, 'r', encoding='utf-8') as f:
                        first_line = f.readline()
                        entry = json.loads(first_line)
                        workflows.append({
                            "workflow_id": entry.get("workflow_id", session_dir.name),
                            "timestamp": entry.get("timestamp"),
                            "status": "completed" if entry.get("type") == "workflow_end" else "running",
                            "session_dir": str(session_dir)
                        })
            except Exception:
                pass

        return workflows

    @staticmethod
    def get_workflow_log(workflow_id: str, log_dir: Optional[Path] = None) -> Optional[WorkflowLog]:
        """获取指定工作流的完整日志"""
        log_dir = log_dir or Config.LOGS_DIR

        # 查找匹配的 session 目录
        for session_dir in log_dir.glob(f"wf_*_{workflow_id[:8]}"):
            full_log_file = session_dir / "workflow_full.json"
            if full_log_file.exists():
                try:
                    with open(full_log_file, 'r', encoding='utf-8') as f:
                        data = json.load(f)
                        # 重建 WorkflowLog 对象
                        return WorkflowLog(**data)
                except Exception:
                    pass

        return None

    @staticmethod
    def get_workflow_summary(workflow_id: str, log_dir: Optional[Path] = None) -> Optional[Dict[str, Any]]:
        """获取工作流摘要"""
        log = LogQuery.get_workflow_log(workflow_id, log_dir)
        if not log:
            return None

        return {
            "workflow_id": log.workflow_id,
            "user_input": log.user_input,
            "status": log.status,
            "started_at": log.started_at,
            "completed_at": log.completed_at,
            "stages": [
                {
                    "name": s.stage_name,
                    "status": s.status,
                    "llm_calls": len(s.llm_calls),
                    "tool_calls": len(s.tool_calls)
                }
                for s in log.stages
            ]
        }

    @staticmethod
    def format_workflow_summary(workflow_id: str, log_dir: Optional[Path] = None) -> str:
        """格式化工作流摘要为可读文本"""
        summary = LogQuery.get_workflow_summary(workflow_id, log_dir)
        if not summary:
            return f"工作流 {workflow_id} 不存在"

        output = f"""
工作流: {summary['workflow_id']}
状态: {summary['status']}
开始时间: {summary['started_at']}
完成时间: {summary.get('completed_at', '进行中')}
用户输入: {summary['user_input']}

阶段:
"""
        for stage in summary["stages"]:
            output += f"  - {stage['name']}: {stage['status']}"
            output += f" (LLM: {stage['llm_calls']}, 工具: {stage['tool_calls']})\n"

        return output
