#!/usr/bin/env python3
"""
钩子测试脚本 - 验证正确的 hooks 用法

测试两种格式：
1. 当前工程使用的格式: {"hooks": [func]}
2. SDK 文档中的格式: HookMatcher(hooks=[func])
"""

import asyncio
import sys
from pathlib import Path

# 添加项目路径
sys.path.insert(0, str(Path(__file__).parent))

from claude_agent_sdk import (
    ClaudeSDKClient,
    ClaudeAgentOptions,
    HookMatcher,
)


# ================================
# 测试钩子函数
# ================================

async def pre_tool_hook_v1(input_data: dict, tool_use_id: str, context):
    """钩子函数 - 版本1（当前工程使用）"""
    tool_name = input_data.get("tool_name", "unknown")
    print(f"[V1-Pre] 工具调用: {tool_name}")
    return {}


async def post_tool_hook_v1(input_data: dict, tool_use_id: str, context):
    """钩子函数 - 版本1（当前工程使用）"""
    tool_name = input_data.get("tool_name", "unknown")
    print(f"[V1-Post] 工具完成: {tool_name}")
    return {}


async def pre_tool_hook_v2(input_data: dict, tool_use_id: str, context):
    """钩子函数 - 版本2（使用 HookMatcher）"""
    tool_name = input_data.get("tool_name", "unknown")
    print(f"[V2-Pre] 工具调用: {tool_name}")
    return {}


async def post_tool_hook_v2(input_data: dict, tool_use_id: str, context):
    """钩子函数 - 版本2（使用 HookMatcher）"""
    tool_name = input_data.get("tool_name", "unknown")
    print(f"[V2-Post] 工具完成: {tool_name}")
    return {}


# ================================
# 测试格式1：当前工程使用的格式
# ================================

def get_hooks_v1():
    """当前工程使用的钩子格式"""
    return {
        "PreToolUse": [{"hooks": [pre_tool_hook_v1]}],
        "PostToolUse": [{"hooks": [post_tool_hook_v1]}]
    }


# ================================
# 测试格式2：使用 HookMatcher 的格式
# ================================

def get_hooks_v2():
    """使用 HookMatcher 的钩子格式"""
    return {
        "PreToolUse": [HookMatcher(hooks=[pre_tool_hook_v2])],
        "PostToolUse": [HookMatcher(hooks=[post_tool_hook_v2])]
    }


# ================================
# 测试函数
# ================================

async def test_hooks_format(hooks_dict, format_name):
    """测试钩子格式"""
    print(f"\n{'='*60}")
    print(f"测试格式: {format_name}")
    print('='*60)

    # 检查 hooks_dict 的结构
    print(f"hooks_dict 类型: {type(hooks_dict)}")
    print(f"hooks_dict 内容: {hooks_dict}")

    # 尝试创建 options
    try:
        options = ClaudeAgentOptions(
            env={
                "ANTHROPIC_BASE_URL": "https://open.bigmodel.cn/api/anthropic",
                "ANTHROPIC_AUTH_TOKEN": "dummy",
                "ANTHROPIC_API_KEY": "dummy",
            },
            model="glm-4.7",
            system_prompt="你是一个测试助手。",
            hooks=hooks_dict,
            allowed_tools=["Read"],
            max_turns=2
        )
        print(f"✅ Options 创建成功")
        print(f"   options.hooks 类型: {type(options.hooks)}")
        print(f"   options.hooks 内容: {options.hooks}")
    except Exception as e:
        print(f"❌ Options 创建失败: {e}")
        import traceback
        traceback.print_exc()


# ================================
# 主函数
# ================================

async def main():
    """主测试函数"""
    print("\n" + "="*60)
    print("钩子格式验证测试")
    print("="*60)

    # 检查 HookMatcher 是否存在
    print(f"\nHookMatcher 类: {HookMatcher}")
    print(f"HookMatcher 模块: {HookMatcher.__module__}")

    # 查看 HookMatcher 的签名
    import inspect
    sig = inspect.signature(HookMatcher)
    print(f"HookMatcher 签名: {sig}")

    # 查看 HookMatcher 的参数
    params = sig.parameters
    for param_name, param in params.items():
        print(f"  - {param_name}: {param.annotation} = {param.default}")

    # 测试两种格式
    await test_hooks_format(get_hooks_v1(), "当前工程格式 (v1)")
    await test_hooks_format(get_hooks_v2(), "HookMatcher 格式 (v2)")

    print(f"\n{'='*60}")
    print("结论:")
    print('='*60)

    print("""
根据 SDK 文档和实际测试结果：

1. 当前工程格式 (v1):
   hooks = {
       "PreToolUse": [{"hooks": [func]}],
       "PostToolUse": [{"hooks": [func]}]
   }

   优点: 简单直接
   缺点: 不符合 SDK 文档的标准格式

2. HookMatcher 格式 (v2):
   hooks = {
       "PreToolUse": [HookMatcher(hooks=[func])],
       "PostToolUse": [HookMatcher(hooks=[func])]
   }

   优点: 符合 SDK 文档的标准格式
   缺点: 需要额外的包装

推荐: 使用 HookMatcher 格式 (v2)，因为它是 SDK 文档中的标准用法。
    """)


if __name__ == "__main__":
    asyncio.run(main())
