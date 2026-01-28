#!/usr/bin/env python3
"""
测试新加入的 MCP 工具是否正常工作
"""

import asyncio
import os
import json
from pathlib import Path

from claude_agent_sdk import (
    query,
    ClaudeAgentOptions,
)


def load_mcp_config():
    """从 .mcp.json 加载 MCP 配置 - 只加载 HTTP 类型"""
    mcp_json_path = Path(__file__).parent / ".mcp.json"
    with open(mcp_json_path) as f:
        config = json.load(f)
    all_servers = config.get("mcpServers", {})
    # 只使用 HTTP 类型的 MCP（stdio 类型需要 subprocess，可能有环境变量问题）
    http_servers = {k: v for k, v in all_servers.items() if v.get("type") == "http"}
    print(f"过滤前: {len(all_servers)} 个, 过滤后(HTTP): {len(http_servers)} 个")
    return http_servers


async def test_mcps():
    """测试所有 MCP 工具"""
    print("\n" + "=" * 60)
    print("AgentForge MCP 工具测试")
    print("=" * 60)

    # 加载 MCP 配置
    mcp_servers = load_mcp_config()
    print(f"\n已加载 {len(mcp_servers)} 个 MCP 服务器:")
    for name in mcp_servers:
        print(f"  - {name}")

    # 获取项目根目录
    project_root = Path(__file__).parent

    # 确保 env 都有值，过滤掉 None
    env_vars = {
        "ANTHROPIC_BASE_URL": os.getenv("ANTHROPIC_BASE_URL", "https://open.bigmodel.cn/api/anthropic"),
        "ANTHROPIC_API_KEY": os.getenv("ANTHROPIC_API_KEY", ""),
    }
    # 只设置非 None 的值
    env_vars = {k: v for k, v in env_vars.items() if v is not None}
    print(f"\n环境变量: {list(env_vars.keys())}")

    options = ClaudeAgentOptions(
        env=env_vars,
        model=os.getenv("AGENTFORGE_MODEL", "glm-4.7"),
        mcp_servers=mcp_servers,
        allowed_tools=[
            # zread 工具
            "mcp__zread__search_doc",
            "mcp__zread__get_repo_structure",
            "mcp__zread__read_file",
            # web-search-prime 工具
            "mcp__web-search-prime__webSearchPrime",
            # web-reader 工具
            "mcp__web-reader__webReader",
        ],
        permission_mode="bypassPermissions",
        max_turns=10,
        cwd=str(project_root),
        setting_sources=["user"],
    )

    prompt = """请执行以下任务来测试 MCP 工具：

1. 搜索 "北京今天天气"
2. 读取 https://github.com/langchain-ai/langchain 网页内容
3. 查看 openhands 的项目结构

请报告每个工具的测试结果。"""

    async for message in query(prompt=prompt, options=options):
        if hasattr(message, 'content'):
            for block in message.content:
                if hasattr(block, 'text'):
                    print(block.text)
    print("\n✅ 测试完成")
    return True


async def main():
    """运行测试"""
    from dotenv import load_dotenv

    load_dotenv()

    await test_mcps()


if __name__ == "__main__":
    asyncio.run(main())
