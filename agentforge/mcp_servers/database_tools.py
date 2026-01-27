"""
Database MCP 服务器
提供数据库配置管理工具
"""

import uuid
from datetime import datetime
from pathlib import Path
from typing import Any, Dict
from claude_agent_sdk import tool, create_sdk_mcp_server

from agentforge.database.database import DatabaseFactory
from agentforge.database.models import (
    Source, SourceType, AdminTool, AdminToolType,
    AgentTool, Agent, AgentFramework, AgentStatus,
    SourceConfig, DockerConfig, AgentConfig, CodeTemplate,
    AgentToolConfig
)
from agentforge import Config


# ================================
# 信源管理工具
# ================================

@tool(
    "database_save_source",
    "保存信源配置到数据库",
    {
        "name": {"type": "string"},
        "type": {"type": "string"},
        "description": {"type": "string"},
        "docker_image": {"type": "string"},
        "version": {"type": "string"},
        "port": {"type": "integer"},
        "environment": {"type": "object"},
        "volumes": {"type": "array", "items": {"type": "string"}},
        "healthcheck": {"type": "object"},
        "dockerfile_content": {"type": "string"},
        "compose_config": {"type": "object"},
        "tags": {"type": "array", "items": {"type": "string"}}
    }
)
async def database_save_source(args: Dict[str, Any]) -> Dict[str, Any]:
    """保存信源配置到数据库"""
    try:
        db = DatabaseFactory.get_source_database()

        # 检查是否已存在
        existing = db.find_by_name(args["name"])
        source_id = existing.id if existing else str(uuid.uuid4())

        config = SourceConfig(
            docker_image=args["docker_image"],
            version=args["version"],
            port=args["port"],
            environment=args.get("environment", {}),
            volumes=args.get("volumes", []),
            healthcheck=args.get("healthcheck")
        )

        docker_config = None
        if "dockerfile_content" in args:
            docker_config = DockerConfig(
                base_image=args["docker_image"],
                dockerfile_content=args.get("dockerfile_content"),
                compose_config=args.get("compose_config")
            )

        source = Source(
            id=source_id,
            name=args["name"],
            type=SourceType(args["type"]),
            description=args["description"],
            config=config,
            docker_config=docker_config,
            tags=args.get("tags", []),
            success_count=existing.success_count if existing else 0
        )

        saved_id = db.save(source)

        return {
            "content": [{
                "type": "text",
                "text": f"信源配置已保存: {args['name']} (ID: {saved_id})\n"
                       f"成功次数: {source.success_count + 1}"
            }]
        }
    except Exception as e:
        return {
            "content": [{
                "type": "text",
                "text": f"保存失败: {str(e)}"
            }],
            "is_error": True
        }


@tool(
    "database_query_sources",
    "查询信源数据库（按成功次数排序）",
    {
        "source_type": {"type": "string"},
        "sort_by": {"type": "string"},
        "sort_order": {"type": "string"},
        "limit": {"type": "integer"}
    }
)
async def database_query_sources(args: Dict[str, Any]) -> Dict[str, Any]:
    """查询信源数据库"""
    try:
        db = DatabaseFactory.get_source_database()

        sources = db.query(
            source_type=args.get("source_type"),
            sort_by=args.get("sort_by", "success_count"),
            sort_order=args.get("sort_order", "desc"),
            limit=args.get("limit", 10)
        )

        result = []
        for source in sources:
            result.append({
                "id": source.id,
                "name": source.name,
                "type": source.type.value,
                "description": source.description,
                "docker_image": source.config.docker_image,
                "version": source.config.version,
                "port": source.config.port,
                "success_count": source.success_count,
                "tags": source.tags
            })

        return {
            "content": [{
                "type": "text",
                "text": f"找到 {len(result)} 个信源配置:\n" +
                       "\n".join([
                           f"- {s['name']} ({s['type']}): "
                           f"{s['docker_image']}, 成功次数: {s['success_count']}"
                           for s in result
                       ])
            }]
        }
    except Exception as e:
        return {
            "content": [{
                "type": "text",
                "text": f"查询失败: {str(e)}"
            }],
            "is_error": True
        }


@tool(
    "database_list_sources",
    "列出数据库所有记录",
    {}
)
async def database_list_sources(args: Dict[str, Any]) -> Dict[str, Any]:
    """列出所有信源"""
    try:
        db = DatabaseFactory.get_source_database()
        sources = db.list_all()

        result = []
        for source in sources:
            result.append({
                "id": source.id,
                "name": source.name,
                "type": source.type.value,
                "description": source.description,
                "docker_image": source.config.docker_image,
                "success_count": source.success_count
            })

        return {
            "content": [{
                "type": "text",
                "text": f"数据库中共有 {len(result)} 个信源:\n" +
                       "\n".join([
                           f"- {s['name']} ({s['type']}): 成功次数 {s['success_count']}"
                           for s in result
                       ])
            }]
        }
    except Exception as e:
        return {
            "content": [{
                "type": "text",
                "text": f"查询失败: {str(e)}"
            }],
            "is_error": True
        }


@tool(
    "database_purge_sources",
    "清除信源数据库所有记录",
    {"confirm": {"type": "string", "description": "输入 'yes' 确认删除"}}
)
async def database_purge_sources(args: Dict[str, Any]) -> Dict[str, Any]:
    """清除所有信源"""
    if args.get("confirm") != "yes":
        return {
            "content": [{
                "type": "text",
                "text": "操作已取消：请设置 confirm='yes' 以确认删除"
            }]
        }

    try:
        db = DatabaseFactory.get_source_database()
        count = db.purge()

        return {
            "content": [{
                "type": "text",
                "text": f"已清除 {count} 条信源记录"
            }]
        }
    except Exception as e:
        return {
            "content": [{
                "type": "text",
                "text": f"清除失败: {str(e)}"
            }],
            "is_error": True
        }


# ================================
# 智能体管理工具
# ================================

@tool(
    "database_save_agent",
    "保存智能体配置到数据库",
    {
        "name": {"type": "string"},
        "framework": {"type": "string"},
        "description": {"type": "string"},
        "system_prompt": {"type": "string"},
        "test_prompt": {"type": "string"},
        "docker_image": {"type": "string"},
        "server_port": {"type": "integer"},
        "dependencies": {"type": "array", "items": {"type": "string"}},
        "main_code": {"type": "string"},
        "requirements": {"type": "string"},
        "dockerfile_content": {"type": "string"},
        "source_ids": {"type": "array", "items": {"type": "string"}},
        "tool_ids": {"type": "array", "items": {"type": "string"}}
    }
)
async def database_save_agent(args: Dict[str, Any]) -> Dict[str, Any]:
    """保存智能体配置到数据库"""
    try:
        db = DatabaseFactory.get_agent_database()

        existing = db.find_by_name(args["name"])
        agent_id = existing.id if existing else str(uuid.uuid4())

        config = AgentConfig(
            docker_image=args["docker_image"],
            server_port=args["server_port"],
            dependencies=args.get("dependencies", [])
        )

        docker_config = None
        if "dockerfile_content" in args:
            docker_config = DockerConfig(
                base_image=args["docker_image"],
                dockerfile_content=args.get("dockerfile_content")
            )

        code_template = None
        if "main_code" in args:
            code_template = CodeTemplate(
                main_code=args["main_code"],
                requirements=args.get("requirements", ""),
                additional_files={}
            )

        agent = Agent(
            id=agent_id,
            name=args["name"],
            framework=AgentFramework(args["framework"]),
            description=args["description"],
            system_prompt=args.get("system_prompt", ""),
            test_prompt=args.get("test_prompt", ""),
            config=config,
            docker_config=docker_config,
            code_template=code_template,
            source_ids=args.get("source_ids", []),
            tool_ids=args.get("tool_ids", []),
            status=AgentStatus.ACTIVE,
            success_count=existing.success_count if existing else 0
        )

        saved_id = db.save(agent)

        return {
            "content": [{
                "type": "text",
                "text": f"智能体配置已保存: {args['name']} (ID: {saved_id})\n"
                       f"成功次数: {agent.success_count + 1}"
            }]
        }
    except Exception as e:
        return {
            "content": [{
                "type": "text",
                "text": f"保存失败: {str(e)}"
            }],
            "is_error": True
        }


@tool(
    "database_query_agents",
    "查询智能体数据库（按框架筛选）",
    {
        "framework": {"type": "string"},
        "sort_by": {"type": "string"},
        "sort_order": {"type": "string"},
        "limit": {"type": "integer"}
    }
)
async def database_query_agents(args: Dict[str, Any]) -> Dict[str, Any]:
    """查询智能体数据库"""
    try:
        db = DatabaseFactory.get_agent_database()

        agents = db.query(
            framework=args.get("framework"),
            sort_by=args.get("sort_by", "success_count"),
            sort_order=args.get("sort_order", "desc"),
            limit=args.get("limit", 10)
        )

        result = []
        for agent in agents:
            result.append({
                "id": agent.id,
                "name": agent.name,
                "framework": agent.framework.value,
                "description": agent.description,
                "docker_image": agent.config.docker_image,
                "server_port": agent.config.server_port,
                "success_count": agent.success_count,
                "status": agent.status.value
            })

        return {
            "content": [{
                "type": "text",
                "text": f"找到 {len(result)} 个智能体配置:\n" +
                       "\n".join([
                           f"- {a['name']} ({a['framework']}): "
                           f"{a['docker_image']}, 成功次数: {a['success_count']}"
                           for a in result
                       ])
            }]
        }
    except Exception as e:
        return {
            "content": [{
                "type": "text",
                "text": f"查询失败: {str(e)}"
            }],
            "is_error": True
        }


# ================================
# 管理工具管理
# ================================

@tool(
    "database_save_admin_tool",
    "保存管理工具配置到数据库",
    {
        "name": {"type": "string"},
        "type": {"type": "string"},
        "description": {"type": "string"},
        "source_id": {"type": "string"},
        "port": {"type": "integer"},
        "environment": {"type": "object"},
        "docker_image": {"type": "string"},
        "dockerfile_content": {"type": "string"},
        "access_url": {"type": "string"}
    }
)
async def database_save_admin_tool(args: Dict[str, Any]) -> Dict[str, Any]:
    """保存管理工具配置"""
    try:
        db = DatabaseFactory.get_admin_tool_database()

        existing = db.find_by_name(args["name"])
        tool_id = existing.id if existing else str(uuid.uuid4())

        docker_config = None
        if "docker_image" in args:
            docker_config = DockerConfig(
                base_image=args["docker_image"],
                dockerfile_content=args.get("dockerfile_content")
            )

        config = {}
        if "port" in args:
            config["port"] = args["port"]
        if "environment" in args:
            config["environment"] = args["environment"]

        admin_tool = AdminTool(
            id=tool_id,
            name=args["name"],
            type=AdminToolType(args["type"]),
            description=args["description"],
            source_id=args.get("source_id"),
            config=config,
            docker_config=docker_config,
            access_url=args.get("access_url"),
            success_count=existing.success_count if existing else 0
        )

        saved_id = db.save(admin_tool)

        return {
            "content": [{
                "type": "text",
                "text": f"管理工具配置已保存: {args['name']} (ID: {saved_id})"
            }]
        }
    except Exception as e:
        return {
            "content": [{
                "type": "text",
                "text": f"保存失败: {str(e)}"
            }],
            "is_error": True
        }


# ================================
# 智能体工具管理
# ================================

@tool(
    "database_save_agent_tool",
    "保存智能体工具配置",
    {
        "name": {"type": "string"},
        "description": {"type": "string"},
        "tool_type": {"type": "string"},
        "source_id": {"type": "string"},
        "dependencies": {"type": "array", "items": {"type": "string"}},
        "config_template": {"type": "object"},
        "source_code_path": {"type": "string"}
    }
)
async def database_save_agent_tool(args: Dict[str, Any]) -> Dict[str, Any]:
    """保存智能体工具配置"""
    try:
        db = DatabaseFactory.get_agent_tool_database()

        existing = db.find_by_name(args["name"])
        tool_id = existing.id if existing else str(uuid.uuid4())

        config = AgentToolConfig(
            dependencies=args.get("dependencies", []),
            config_template=args.get("config_template", {})
        )

        agent_tool = AgentTool(
            id=tool_id,
            name=args["name"],
            description=args["description"],
            tool_type=args["tool_type"],
            source_id=args.get("source_id"),
            config=config,
            source_code_path=args.get("source_code_path"),
            success_count=existing.success_count if existing else 0
        )

        saved_id = db.save(agent_tool)

        return {
            "content": [{
                "type": "text",
                "text": f"智能体工具配置已保存: {args['name']} (ID: {saved_id})"
            }]
        }
    except Exception as e:
        return {
            "content": [{
                "type": "text",
                "text": f"保存失败: {str(e)}"
            }],
            "is_error": True
        }


# ================================
# 全局管理工具
# ================================

@tool(
    "database_list_all",
    "列出数据库所有记录",
    {"database_type": {"type": "string", "enum": ["all", "sources", "agents", "admin_tools", "agent_tools"]}}
)
async def database_list_all(args: Dict[str, Any]) -> Dict[str, Any]:
    """列出数据库所有记录"""
    try:
        db_type = args.get("database_type", "all")
        result = {}

        if db_type in ["all", "sources"]:
            db = DatabaseFactory.get_source_database()
            sources = db.list_all()
            result["sources"] = [
                {"name": s.name, "type": s.type.value, "success_count": s.success_count}
                for s in sources
            ]

        if db_type in ["all", "agents"]:
            db = DatabaseFactory.get_agent_database()
            agents = db.list_all()
            result["agents"] = [
                {"name": a.name, "framework": a.framework.value, "success_count": a.success_count}
                for a in agents
            ]

        if db_type in ["all", "admin_tools"]:
            db = DatabaseFactory.get_admin_tool_database()
            tools = db.list_all()
            result["admin_tools"] = [
                {"name": t.name, "type": t.type.value, "success_count": t.success_count}
                for t in tools
            ]

        if db_type in ["all", "agent_tools"]:
            db = DatabaseFactory.get_agent_tool_database()
            tools = db.list_all()
            result["agent_tools"] = [
                {"name": t.name, "tool_type": t.tool_type, "success_count": t.success_count}
                for t in tools
            ]

        output = "数据库内容:\n"
        for key, items in result.items():
            output += f"\n{key} ({len(items)} 条):\n"
            for item in items:
                output += f"  - {item}\n"

        return {
            "content": [{
                "type": "text",
                "text": output
            }]
        }
    except Exception as e:
        return {
            "content": [{
                "type": "text",
                "text": f"查询失败: {str(e)}"
            }],
            "is_error": True
        }


@tool(
    "database_purge",
    "清除数据库所有记录",
    {"confirm": {"type": "string", "description": "输入 'yes' 确认删除"}}
)
async def database_purge(args: Dict[str, Any]) -> Dict[str, Any]:
    """清除数据库所有记录"""
    if args.get("confirm") != "yes":
        return {
            "content": [{
                "type": "text",
                "text": "操作已取消：请设置 confirm='yes' 以确认删除"
            }]
        }

    try:
        counts = DatabaseFactory.purge_all()

        return {
            "content": [{
                "type": "text",
                "text": f"已清除所有数据库记录:\n" +
                       f"  - 信源: {counts['sources']} 条\n" +
                       f"  - 智能体: {counts['agents']} 条\n" +
                       f"  - 管理工具: {counts['admin_tools']} 条\n" +
                       f"  - 智能体工具: {counts['agent_tools']} 条"
            }]
        }
    except Exception as e:
        return {
            "content": [{
                "type": "text",
                "text": f"清除失败: {str(e)}"
            }],
            "is_error": True
        }


# ================================
# 创建 MCP 服务器
# ================================

def create_database_mcp_server():
    """创建数据库 MCP 服务器"""
    return create_sdk_mcp_server(
        name="database",
        version="1.0.0",
        tools=[
            database_save_source,
            database_query_sources,
            database_list_sources,
            database_purge_sources,
            database_save_agent,
            database_query_agents,
            database_save_admin_tool,
            database_save_agent_tool,
            database_list_all,
            database_purge,
        ]
    )
