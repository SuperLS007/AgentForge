"""
Docker MCP 服务器
提供 Docker 操作的工具
"""

import subprocess
import json
import asyncio
from typing import Any, Dict
from claude_agent_sdk import tool, create_sdk_mcp_server


# ================================
# Docker 工具函数
# ================================

async def _run_docker_command(args: list[str]) -> tuple[bool, str, str]:
    """运行 Docker 命令"""
    try:
        process = await asyncio.create_subprocess_exec(
            *args,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE
        )
        stdout, stderr = await process.communicate()

        success = process.returncode == 0
        return (
            success,
            stdout.decode('utf-8', errors='replace'),
            stderr.decode('utf-8', errors='replace')
        )
    except Exception as e:
        return False, "", str(e)


# ================================
# MCP 工具定义
# ================================

@tool(
    "docker_run_container",
    "运行 Docker 容器",
    {
        "image": str,
        "name": str,
        "ports": {"type": "array", "items": {"type": "string"}},
        "environment": {"type": "object"},
        "volumes": {"type": "array", "items": {"type": "string"}},
        "detach": {"type": "boolean"},
        "command": {"type": "string"}
    }
)
async def docker_run_container(args: Dict[str, Any]) -> Dict[str, Any]:
    """运行 Docker 容器"""
    image = args.get("image", "")
    name = args.get("name", "")
    ports = args.get("ports", [])
    environment = args.get("environment", {})
    volumes = args.get("volumes", [])
    detach = args.get("detach", True)
    command = args.get("command", "")

    cmd = ["docker", "run"]

    if detach:
        cmd.append("-d")

    if name:
        cmd.extend(["--name", name])

    for port in ports:
        cmd.extend(["-p", port])

    for key, value in environment.items():
        cmd.extend(["-e", f"{key}={value}"])

    for volume in volumes:
        cmd.extend(["-v", volume])

    cmd.append(image)

    if command:
        cmd.extend(command.split())

    success, stdout, stderr = await _run_docker_command(cmd)

    return {
        "content": [{
            "type": "text",
            "text": f"容器运行 {'成功' if success else '失败'}\n"
                   f"输出: {stdout}\n"
                   f"错误: {stderr}" if not success else f"容器 ID: {stdout.strip()}"
        }],
        "is_error": not success
    }


@tool(
    "docker_stop_container",
    "停止运行中的容器",
    {
        "container": {"type": "string"},
        "force": {"type": "boolean"}
    }
)
async def docker_stop_container(args: Dict[str, Any]) -> Dict[str, Any]:
    """停止容器"""
    container = args.get("container", "")
    force = args.get("force", False)

    cmd = ["docker", "stop"]
    if force:
        cmd.append("--time=0")
    cmd.append(container)

    success, stdout, stderr = await _run_docker_command(cmd)

    return {
        "content": [{
            "type": "text",
            "text": f"容器 {'已停止' if success else '停止失败'}\n"
                   f"输出: {stdout}\n"
                   f"错误: {stderr}" if not success else f"容器 {container} 已停止"
        }],
        "is_error": not success
    }


@tool(
    "docker_remove_container",
    "删除容器",
    {
        "container": {"type": "string"},
        "force": {"type": "boolean"},
        "volumes": {"type": "boolean"}
    }
)
async def docker_remove_container(args: Dict[str, Any]) -> Dict[str, Any]:
    """删除容器"""
    container = args.get("container", "")
    force = args.get("force", False)
    volumes = args.get("volumes", False)

    cmd = ["docker", "rm"]
    if force:
        cmd.append("-f")
    if volumes:
        cmd.append("-v")
    cmd.append(container)

    success, stdout, stderr = await _run_docker_command(cmd)

    return {
        "content": [{
            "type": "text",
            "text": f"容器 {'已删除' if success else '删除失败'}\n"
                   f"输出: {stdout}\n"
                   f"错误: {stderr}" if not success else f"容器 {container} 已删除"
        }],
        "is_error": not success
    }


@tool(
    "docker_inspect_container",
    "查看容器详细信息",
    {"container": {"type": "string"}}
)
async def docker_inspect_container(args: Dict[str, Any]) -> Dict[str, Any]:
    """检查容器状态"""
    container = args.get("container", "")

    cmd = ["docker", "inspect", container]
    success, stdout, stderr = await _run_docker_command(cmd)

    if success:
        try:
            inspect_data = json.loads(stdout)
            return {
                "content": [{
                    "type": "text",
                    "text": json.dumps(inspect_data, ensure_ascii=False, indent=2)
                }]
            }
        except json.JSONDecodeError:
            pass

    return {
        "content": [{
            "type": "text",
            "text": f"检查失败: {stderr}"
        }],
        "is_error": True
    }


@tool(
    "docker_list_containers",
    "列出所有容器",
    {
        "all": {"type": "boolean"},
        "filters": {"type": "object"}
    }
)
async def docker_list_containers(args: Dict[str, Any]) -> Dict[str, Any]:
    """列出容器"""
    all_containers = args.get("all", True)
    filters = args.get("filters", {})

    cmd = ["docker", "ps"]
    if all_containers:
        cmd.append("-a")

    for key, value in filters.items():
        cmd.extend(["--filter", f"{key}={value}"])

    cmd.extend(["--format", "json"])

    success, stdout, stderr = await _run_docker_command(cmd)

    if success:
        try:
            containers = json.loads(stdout)
            return {
                "content": [{
                    "type": "text",
                    "text": json.dumps(containers, ensure_ascii=False, indent=2)
                }]
            }
        except json.JSONDecodeError:
            return {
                "content": [{
                    "type": "text",
                    "text": stdout
                }]
            }

    return {
        "content": [{
            "type": "text",
            "text": f"列出容器失败: {stderr}"
        }],
        "is_error": True
    }


@tool(
    "docker_get_container_logs",
    "获取容器日志",
    {
        "container": {"type": "string"},
        "tail": {"type": "integer"},
        "timestamps": {"type": "boolean"}
    }
)
async def docker_get_container_logs(args: Dict[str, Any]) -> Dict[str, Any]:
    """获取容器日志"""
    container = args.get("container", "")
    tail = args.get("tail", 100)
    timestamps = args.get("timestamps", False)

    cmd = ["docker", "logs"]
    if timestamps:
        cmd.append("-t")
    cmd.extend(["--tail", str(tail), container])

    success, stdout, stderr = await _run_docker_command(cmd)

    return {
        "content": [{
            "type": "text",
            "text": f"容器 {container} 日志:\n{stdout}" if success else f"获取日志失败: {stderr}"
        }],
        "is_error": not success
    }


@tool(
    "docker_pull_image",
    "拉取 Docker 镜像",
    {"image": {"type": "string"}}
)
async def docker_pull_image(args: Dict[str, Any]) -> Dict[str, Any]:
    """拉取镜像"""
    image = args.get("image", "")

    cmd = ["docker", "pull", image]
    success, stdout, stderr = await _run_docker_command(cmd)

    return {
        "content": [{
            "type": "text",
            "text": f"镜像 {'拉取成功' if success else '拉取失败'}\n"
                   f"输出: {stdout}\n"
                   f"错误: {stderr}" if not success else f"镜像 {image} 拉取成功"
        }],
        "is_error": not success
    }


@tool(
    "docker_create_network",
    "创建 Docker 网络",
    {
        "name": {"type": "string"},
        "driver": {"type": "string"}
    }
)
async def docker_create_network(args: Dict[str, Any]) -> Dict[str, Any]:
    """创建网络"""
    name = args.get("name", "")
    driver = args.get("driver", "bridge")

    cmd = ["docker", "network", "create", "-d", driver, name]
    success, stdout, stderr = await _run_docker_command(cmd)

    return {
        "content": [{
            "type": "text",
            "text": f"网络 {'创建成功' if success else '创建失败'}\n"
                   f"输出: {stdout}\n"
                   f"错误: {stderr}" if not success else f"网络 {name} 创建成功"
        }],
        "is_error": not success
    }


@tool(
    "docker_exec_container",
    "在容器内执行命令",
    {
        "container": {"type": "string"},
        "command": {"type": "string"},
        "interactive": {"type": "boolean"}
    }
)
async def docker_exec_container(args: Dict[str, Any]) -> Dict[str, Any]:
    """在容器内执行命令"""
    container = args.get("container", "")
    command = args.get("command", "")
    interactive = args.get("interactive", False)

    cmd = ["docker", "exec"]
    if interactive:
        cmd.append("-it")
    cmd.extend([container, "sh", "-c", command])

    success, stdout, stderr = await _run_docker_command(cmd)

    return {
        "content": [{
            "type": "text",
            "text": f"执行结果:\n{stdout}\n"
                   f"错误: {stderr}" if stderr else ""
        }],
        "is_error": not success
    }


@tool(
    "docker_compose_up",
    "启动 docker-compose 服务",
    {
        "compose_file": {"type": "string"},
        "detach": {"type": "boolean"},
        "build": {"type": "boolean"}
    }
)
async def docker_compose_up(args: Dict[str, Any]) -> Dict[str, Any]:
    """启动 docker-compose 服务

    注意：使用新版 Docker Compose v2 命令格式（无 -）
    启动：docker compose up -d
    停止：docker compose down -v
    """
    compose_file = args.get("compose_file", "docker-compose.yml")
    detach = args.get("detach", True)
    build = args.get("build", False)

    # 使用新版 Docker Compose v2 命令格式（无 -）
    cmd = ["docker", "compose"]
    if compose_file != "docker-compose.yml":
        cmd.extend(["-f", compose_file])

    cmd.append("up")
    if detach:
        cmd.append("-d")
    if build:
        cmd.append("--build")

    success, stdout, stderr = await _run_docker_command(cmd)

    return {
        "content": [{
            "type": "text",
            "text": f"Docker Compose 启动 {'成功' if success else '失败'}\n"
                   f"输出: {stdout}\n"
                   f"错误: {stderr}" if not success else f"服务已启动"
        }],
        "is_error": not success
    }


@tool(
    "docker_compose_down",
    "停止 docker-compose 服务",
    {
        "compose_file": {"type": "string"},
        "volumes": {"type": "boolean"},
        "remove_orphans": {"type": "boolean"}
    }
)
async def docker_compose_down(args: Dict[str, Any]) -> Dict[str, Any]:
    """停止 docker-compose 服务

    注意：使用新版 Docker Compose v2 命令格式（无 -）
    启动：docker compose up -d
    停止：docker compose down -v
    """
    compose_file = args.get("compose_file", "docker-compose.yml")
    volumes = args.get("volumes", True)
    remove_orphans = args.get("remove_orphans", False)

    # 使用新版 Docker Compose v2 命令格式（无 -）
    cmd = ["docker", "compose"]
    if compose_file != "docker-compose.yml":
        cmd.extend(["-f", compose_file])

    cmd.append("down")
    if volumes:
        cmd.append("-v")
    if remove_orphans:
        cmd.append("--remove-orphans")

    success, stdout, stderr = await _run_docker_command(cmd)

    return {
        "content": [{
            "type": "text",
            "text": f"Docker Compose 停止 {'成功' if success else '失败'}\n"
                   f"输出: {stdout}\n"
                   f"错误: {stderr}" if not success else f"服务已停止"
        }],
        "is_error": not success
    }


@tool(
    "docker_compose_logs",
    "获取 docker-compose 服务日志",
    {
        "compose_file": {"type": "string"},
        "service": {"type": "string"},
        "tail": {"type": "integer"},
        "follow": {"type": "boolean"}
    }
)
async def docker_compose_logs(args: Dict[str, Any]) -> Dict[str, Any]:
    """获取 docker-compose 服务日志"""
    compose_file = args.get("compose_file", "docker-compose.yml")
    service = args.get("service", "")
    tail = args.get("tail", 100)
    follow = args.get("follow", False)

    cmd = ["docker", "compose"]
    if compose_file != "docker-compose.yml":
        cmd.extend(["-f", compose_file])

    cmd.append("logs")
    cmd.extend(["--tail", str(tail)])

    if service:
        cmd.append(service)

    if follow:
        cmd.append("-f")

    success, stdout, stderr = await _run_docker_command(cmd)

    return {
        "content": [{
            "type": "text",
            "text": f"日志输出:\n{stdout}" if success else f"获取日志失败: {stderr}"
        }],
        "is_error": not success
    }


@tool(
    "docker_compose_ps",
    "列出 docker-compose 服务状态",
    {"compose_file": {"type": "string"}}
)
async def docker_compose_ps(args: Dict[str, Any]) -> Dict[str, Any]:
    """列出 docker-compose 服务状态"""
    compose_file = args.get("compose_file", "docker-compose.yml")

    cmd = ["docker", "compose"]
    if compose_file != "docker-compose.yml":
        cmd.extend(["-f", compose_file])

    cmd.append("ps")

    success, stdout, stderr = await _run_docker_command(cmd)

    return {
        "content": [{
            "type": "text",
            "text": f"服务状态:\n{stdout}" if success else f"获取状态失败: {stderr}"
        }],
        "is_error": not success
    }


# ================================
# 创建 MCP 服务器
# ================================

def create_docker_mcp_server():
    """创建 Docker MCP 服务器"""
    return create_sdk_mcp_server(
        name="docker",
        version="1.0.0",
        tools=[
            docker_run_container,
            docker_stop_container,
            docker_remove_container,
            docker_inspect_container,
            docker_list_containers,
            docker_get_container_logs,
            docker_pull_image,
            docker_create_network,
            docker_exec_container,
            docker_compose_up,
            docker_compose_down,
            docker_compose_logs,
            docker_compose_ps,
        ]
    )
