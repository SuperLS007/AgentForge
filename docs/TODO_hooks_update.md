# 钩子 (Hooks) 待更新记录

## 问题

当前工程使用的钩子格式不符合 SDK 文档的标准格式。

## 当前格式 (engine.py 第 1244-1247 行)

```python
return {
    "PreToolUse": [{"hooks": [pre_tool_hook]}],
    "PostToolUse": [{"hooks": [post_tool_hook]}]
}
```

## SDK 文档标准格式

```python
from claude_agent_sdk import HookMatcher

return {
    "PreToolUse": [HookMatcher(hooks=[pre_tool_hook])],
    "PostToolUse": [HookMatcher(hooks=[post_tool_hook])]
}
```

## HookMatcher 参数

```python
HookMatcher(
    matcher: str | None = None,  # 可选的匹配器字符串
    hooks: list[Callable],         # 钩子函数列表
    timeout: float | None = None   # 可选的超时时间
)
```

## 待修改文件

1. **engine.py** - `_create_logging_hooks` 方法（约第 1244-1247 行）
   - 需要导入 `HookMatcher`
   - 将返回值改为使用 `HookMatcher` 包装

2. **logger.py** - `create_logging_hook` 函数（如有）
   - 同样需要改为 `HookMatcher` 格式

## 修改前需要确认

- [ ] 确认钩子功能在实际运行中是否正常工作
- [ ] 测试修改后是否影响现有功能

## 修改代码示例

```python
# 导入 HookMatcher
from claude_agent_sdk import HookMatcher

def _create_logging_hooks(self) -> dict:
    """创建日志钩子 - 改进版，使用 HookMatcher"""
    tool_call_counter = {"count": 0}
    text_block_counter = {"count": 0}

    async def pre_tool_hook(input_data: dict, tool_use_id: str, context):
        tool_name = input_data.get("tool_name", "unknown")
        tool_call_counter["count"] += 1
        self.logger.log_info(f"[工具调用 #{tool_call_counter['count']}] 开始: {tool_name}")
        return {}

    async def post_tool_hook(input_data: dict, tool_use_id: str, context):
        tool_name = input_data.get("tool_name", "unknown")
        self.logger.log_info(f"[工具调用 #{tool_call_counter['count']}] 完成: {tool_name}")
        return {}

    return {
        "PreToolUse": [HookMatcher(hooks=[pre_tool_hook])],
        "PostToolUse": [HookMatcher(hooks=[post_tool_hook])]
    }
```

## 参考资料

- SDK 文档位置: `/home/jerry/Claude/claude-agent-sdk/docs/06-hooks.md`
- SDK 类型定义: `claude_agent_sdk.types.HookMatcher`

---

## 创建时间

2026-01-29 (由 Claude Code 创建)
