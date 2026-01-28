#!/usr/bin/env python3
"""
测试脚本：创建 OpenHands 智能体
"""
import asyncio
import sys
from pathlib import Path

# 添加项目根目录到 Python 路径
sys.path.insert(0, str(Path(__file__).parent))

from agentforge.workflow.engine import WorkflowEngine


async def main():
    """运行测试"""
    print("=" * 60)
    print("AgentForge 测试")
    print("测试输入: 创建一个openhands框架的能与本地网站交互、能跟终端交互的智能体")
    print("=" * 60)
    print()

    user_input = "创建一个openhands框架的能与本地网站交互、能跟终端交互的智能体"

    print(f"用户输入: {user_input}")
    print(f"验证模式: auto")
    print()
    print("开始执行工作流...")
    print("-" * 60)

    engine = WorkflowEngine(validation_mode="auto")
    context = await engine.run(user_input)

    print("-" * 60)
    print()
    print("工作流执行完成!")
    print()
    print(f"工作流 ID: {context.workflow_id}")
    print(f"完成的阶段: {', '.join(context.stages_completed)}")
    print()

    if context.error_message:
        print(f"错误信息: {context.error_message}")
    elif context.resource_build:
        import json
        build_data = json.loads(context.resource_build) if isinstance(context.resource_build, str) else context.resource_build
        if "output_dir" in build_data:
            print(f"输出目录: {build_data['output_dir']}")

    print()
    print(f"日志目录: {context.workflow_id}")


if __name__ == "__main__":
    asyncio.run(main())
