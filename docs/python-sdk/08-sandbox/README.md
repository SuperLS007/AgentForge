# 08. 沙盒配置 (Sandbox Configuration)

沙盒配置用于启用命令沙盒并配置网络限制。

---

## 目录

1. [SandboxSettings](#sandboxsettings)
2. [SandboxNetworkConfig](#sandboxnetworkconfig)
3. [SandboxIgnoreViolations](#sandboxignoreviolations)
4. [非沙盒命令的权限回退](#非沙盒命令的权限回退)

---

## SandboxSettings

沙盒行为配置。使用此项启用命令沙盒并配置网络限制。

```python
class SandboxSettings(TypedDict, total=False):
    enabled: bool
    autoAllowBashIfSandboxed: bool
    excludedCommands: list[str]
    allowUnsandboxedCommands: bool
    network: SandboxNetworkConfig
    ignoreViolations: SandboxIgnoreViolations
    enableWeakerNestedSandbox: bool
```

| 属性 | 类型 | 默认值 | 描述 |
|------|------|--------|------|
| `enabled` | `bool` | `False` | 为命令执行启用沙盒模式 |
| `autoAllowBashIfSandboxed` | `bool` | `False` | 启用沙盒时自动批准 bash 命令 |
| `excludedCommands` | `list[str]` | `[]` | 始终绕过沙盒限制的命令（如 `["docker"]`）。这些命令自动以非沙盒方式运行，无需模型参与 |
| `allowUnsandboxedCommands` | `bool` | `False` | 允许模型请求在沙盒外运行命令。当为 `True` 时，模型可以在工具输入中设置 `dangerouslyDisableSandbox`，回退到权限系统 |
| `network` | `SandboxNetworkConfig` | `None` | 特定于网络的沙盒配置 |
| `ignoreViolations` | `SandboxIgnoreViolations` | `None` | 配置要忽略的沙盒违规 |
| `enableWeakerNestedSandbox` | `bool` | `False` | 为兼容性启用较弱的嵌套沙盒 |

> **文件系统和网络访问限制** 不通过沙盒设置配置。它们从权限规则派生：
> - **文件系统读取限制**: 读取拒绝规则
> - **文件系统写入限制**: 编辑允许/拒绝规则
> - **网络限制**: WebFetch 允许/拒绝规则
>
> 对命令执行沙盒使用沙盒设置，对文件系统和网络访问控制使用权限规则。

### 示例用法

```python
from claude_agent_sdk import query, ClaudeAgentOptions, SandboxSettings

sandbox_settings: SandboxSettings = {
    "enabled": True,
    "autoAllowBashIfSandboxed": True,
    "network": {
        "allowLocalBinding": True
    }
}

async for message in query(
    prompt="构建并测试我的项目",
    options=ClaudeAgentOptions(sandbox=sandbox_settings)
):
    print(message)
```

---

## SandboxNetworkConfig

沙盒模式的特定网络配置。

```python
class SandboxNetworkConfig(TypedDict, total=False):
    allowLocalBinding: bool
    allowUnixSockets: list[str]
    allowAllUnixSockets: bool
    httpProxyPort: int
    socksProxyPort: int
```

| 属性 | 类型 | 默认值 | 描述 |
|------|------|--------|------|
| `allowLocalBinding` | `bool` | `False` | 允许进程绑定到本地端口（如开发服务器） |
| `allowUnixSockets` | `list[str]` | `[]` | 进程可以访问的 Unix 套接字路径（如 Docker 套接字） |
| `allowAllUnixSockets` | `bool` | `False` | 允许访问所有 Unix 套接字 |
| `httpProxyPort` | `int` | `None` | 网络请求的 HTTP 代理端口 |
| `socksProxyPort` | `int` | `None` | 网络请求的 SOCKS 代理端口 |

> **Unix 套接字安全**: `allowUnixSockets` 选项可以授予对强大系统服务的访问权限。例如，允许 `/var/run/docker.sock` 实际上通过 Docker API 授予完全的主机系统访问权限，绕过沙盒隔离。仅允许严格必要的 Unix 套接字，并了解每个套接字的安全影响。

---

## SandboxIgnoreViolations

配置忽略特定的沙盒违规。

```python
class SandboxIgnoreViolations(TypedDict, total=False):
    file: list[str]
    network: list[str]
```

| 属性 | 类型 | 默认值 | 描述 |
|------|------|--------|------|
| `file` | `list[str]` | `[]` | 忽略违规的文件路径模式 |
| `network` | `list[str]` | `[]` | 忽略违规的网络模式 |

---

## 非沙盒命令的权限回退

当启用 `allowUnsandboxedCommands` 时，模型可以通过在工具输入中设置 `dangerouslyDisableSandbox: True` 来请求在沙盒外运行命令。这些请求回退到现有的权限系统，意味着你的 `can_use_tool` 处理程序将被调用，允许你实现自定义授权逻辑。

### excludedCommands vs allowUnsandboxedCommands

- `excludedCommands`: 始终绕过沙盒的静态命令列表（如 `["docker"]`）。模型无法控制此项。
- `allowUnsandboxedCommands`: 让模型在运行时通过在工具输入中设置 `dangerouslyDisableSandbox: True` 来决定请求非沙盒执行。

```python
from claude_agent_sdk import query, ClaudeAgentOptions

async def can_use_tool(tool: str, input: dict) -> bool:
    # 检查模型是否请求绕过沙盒
    if tool == "Bash" and input.get("dangerouslyDisableSandbox"):
        # 模型想要在沙盒外运行此命令
        print(f"请求非沙盒命令: {input.get('command')}")

        # 返回 True 允许，False 拒绝
        return is_command_authorized(input.get("command"))
    return True

async def main():
    async for message in query(
        prompt="部署我的应用程序",
        options=ClaudeAgentOptions(
            sandbox={
                "enabled": True,
                "allowUnsandboxedCommands": True  # 模型可以请求非沙盒执行
            },
            permission_mode="default",
            can_use_tool=can_use_tool
        )
    ):
        print(message)
```

此模式使你能够：
- **审计模型请求**: 记录模型何时请求非沙盒执行
- **实现允许列表**: 仅允许特定命令以非沙盒方式运行
- **添加批准工作流**: 要求对特权操作进行明确授权

> 带有 `dangerouslyDisableSandbox: True` 运行的命令具有完全的系统访问权限。确保你的 `can_use_tool` 处理程序仔细验证这些请求。

> 如果 `permission_mode` 设置为 `bypassPermissions` 且启用 `allow_unsandboxed_commands`，模型可以自主地在沙盒外执行命令，无需任何批准提示。这种组合实际上允许模型静默地逃脱沙盒隔离。

---

## 完整沙盒配置示例

### 开发环境配置

```python
from claude_agent_sdk import ClaudeSDKClient, ClaudeAgentOptions

dev_sandbox = {
    "enabled": True,
    "autoAllowBashIfSandboxed": True,
    "network": {
        "allowLocalBinding": True,  # 允许开发服务器
        "allowUnixSockets": ["/var/run/docker.sock"]  # Docker 访问
    },
    "ignoreViolations": {
        "file": ["*.log"],  # 忽略日志文件访问
        "network": ["localhost:*"]
    }
}

options = ClaudeAgentOptions(
    sandbox=dev_sandbox,
    permission_mode="acceptEdits",
    allowed_tools=["Read", "Write", "Bash"]
)

async with ClaudeSDKClient(options=options) as client:
    await client.query("在端口 8000 上启动开发服务器")
    async for msg in client.receive_response():
        print(msg)
```

### 生产环境配置（严格）

```python
from claude_agent_sdk import query, ClaudeAgentOptions

prod_sandbox = {
    "enabled": True,
    "autoAllowBashIfSandboxed": False,  # 需要批准
    "allowUnsandboxedCommands": False,  # 不允许绕过
    "network": {
        "allowLocalBinding": False,
        "allowAllUnixSockets": False
    }
}

async for message in query(
    prompt="运行部署检查",
    options=ClaudeAgentOptions(
        sandbox=prod_sandbox,
        permission_mode="default"  # 需要用户批准
    )
):
    print(message)
```

### CI/CD 配置

```python
ci_sandbox = {
    "enabled": True,
    "autoAllowBashIfSandboxed": True,
    "excludedCommands": ["docker"],  # Docker 需要非沙盒运行
    "allowUnsandboxedCommands": False  # 但不允许模型请求
}

options = ClaudeAgentOptions(
    sandbox=ci_sandbox,
    permission_mode="bypassPermissions",  # CI 自动批准
    allowed_tools=["Read", "Write", "Bash", "Glob"]
)
```
