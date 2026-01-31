"""
Database MCP 服务器
提供数据库配置管理工具

【重要】此 MCP 服务器提供所有数据库操作的正确接口。
智能体必须使用这些工具，禁止自己编写 Python 脚本直接操作数据库。

数据库位置：data/databases/
- sources.db: 信源配置
- agents.db: 智能体配置
- admin_tools.db: 管理工具配置
"""

import uuid
import json
from datetime import datetime
from pathlib import Path
from typing import Any, Dict
from claude_agent_sdk import tool, create_sdk_mcp_server

from agentforge.database.database import DatabaseFactory, get_db_connection
from agentforge.database.models import (
    Source, SourceType, AdminTool, AdminToolType,
    Agent, AgentFramework, AgentStatus,
    SourceConfig, DockerConfig, AgentConfig, CodeTemplate,
    FixRecord
)
from agentforge import Config


# 数据库路径常量（用于在工具返回中明确路径）
DATABASE_PATH_INFO = """
数据库路径说明
所有数据库文件统一存储在：data/databases/
- sources.db: 信源配置数据库
- agents.db: 智能体配置数据库
- admin_tools.db: 管理工具配置数据库

请勿在项目根目录或其他位置创建数据库文件！
"""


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
        "tags": {"type": "array", "items": {"type": "string"}},
        "fixes_applied": {"type": "array", "items": {"type": "object"}, "description": "修复记录列表"},
        "output_directory_path": {"type": "string", "description": "代码输出目录路径，用于复用时参考"}
    }
)
async def database_save_source(args: Dict[str, Any]) -> Dict[str, Any]:
    """保存信源配置到数据库

    增强的参数解析：自动处理字符串格式的 JSON 参数
    """
    try:
        db = DatabaseFactory.get_source_database()

        # 检查是否已存在
        existing = db.find_by_name(args["name"])
        source_id = existing.id if existing else str(uuid.uuid4())

        # 增强的参数解析 - 自动处理字符串格式的 JSON
        def parse_json_arg(value, expect_type=None):
            """自动解析字符串格式的 JSON 参数"""
            if value is None:
                if expect_type == "dict":
                    return {}
                elif expect_type == "list":
                    return []
                return value

            # 如果已经是正确类型，直接返回
            if expect_type == "dict" and isinstance(value, dict):
                return value
            if expect_type == "list" and isinstance(value, list):
                return value

            # 如果是字符串，尝试解析 JSON
            if isinstance(value, str):
                try:
                    parsed = json.loads(value)
                    return parsed
                except json.JSONDecodeError:
                    pass

            # 单值转为列表
            if expect_type == "list" and not isinstance(value, list):
                return [value]

            return value

        # 解析并转换参数
        environment = parse_json_arg(args.get("environment"), "dict")
        volumes = parse_json_arg(args.get("volumes"), "list")
        healthcheck = parse_json_arg(args.get("healthcheck"), "dict")
        compose_config = parse_json_arg(args.get("compose_config"), "dict")
        tags = parse_json_arg(args.get("tags"), "list")
        fixes_applied_raw = parse_json_arg(args.get("fixes_applied"), "list")

        # 转换 port 为整数
        port = args.get("port", 0)
        if isinstance(port, str):
            try:
                port = int(port)
            except ValueError:
                port = 0

        config = SourceConfig(
            docker_image=args["docker_image"],
            version=args["version"],
            port=port,
            environment=environment if isinstance(environment, dict) else {},
            volumes=volumes if isinstance(volumes, list) else [],
            healthcheck=healthcheck if isinstance(healthcheck, dict) else {}
        )

        docker_config = None
        if "dockerfile_content" in args or "output_directory_path" in args:
            docker_config = DockerConfig(
                base_image=args["docker_image"],
                dockerfile_content=args.get("dockerfile_content"),
                compose_config=compose_config if isinstance(compose_config, dict) else {},
                output_directory_path=args.get("output_directory_path")
            )

        # 解析修复记录（使用已解析的 fixes_applied_raw）
        fixes_applied = []
        if fixes_applied_raw:
            for fix_data in fixes_applied_raw:
                fixes_applied.append(FixRecord(
                    issue=fix_data.get("issue", ""),
                    solution=fix_data.get("solution", ""),
                    file_path=fix_data.get("file_path"),
                    line_number=fix_data.get("line_number"),
                    original_code=fix_data.get("original_code"),
                    fixed_code=fix_data.get("fixed_code")
                ))

        source = Source(
            id=source_id,
            name=args["name"],
            type=SourceType(args["type"]),
            description=args["description"],
            config=config,
            docker_config=docker_config,
            tags=tags if isinstance(tags, list) else [],
            fixes_applied=fixes_applied,
            success_count=(existing.success_count + 1) if existing else 1,
            output_directory_path=args.get("output_directory_path")
        )

        saved_id = db.save(source)

        fix_info = f"\n修复记录: {len(fixes_applied)} 条" if fixes_applied else ""
        path_info = f"\n代码路径: {args.get('output_directory_path')}" if args.get("output_directory_path") else ""

        # 在返回中明确数据库路径，引导智能体使用正确路径
        db_path_msg = f"\n数据库文件: {Config.DATABASES_DIR / 'sources.db'}"

        return {
            "content": [{
                "type": "text",
                "text": f"信源配置已通过 MCP 工具保存: {args['name']} (ID: {saved_id})\n"
                       f"成功次数: {source.success_count}"
                       f"{fix_info}{path_info}"
                       f"{db_path_msg}"
            }]
        }
    except Exception as e:
        import traceback
        error_details = f"{str(e)}\n{traceback.format_exc()}"
        return {
            "content": [{
                "type": "text",
                "text": f"保存失败: {str(e)}\n\n详细信息:\n{error_details}"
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
            fix_info = f", 修复: {len(source.fixes_applied)}" if source.fixes_applied else ""
            result.append({
                "id": source.id,
                "name": source.name,
                "type": source.type.value,
                "description": source.description,
                "docker_image": source.config.docker_image,
                "version": source.config.version,
                "port": source.config.port,
                "success_count": source.success_count,
                "fixes_count": len(source.fixes_applied),
                "output_directory": source.output_directory_path,  # 新增
                "tags": source.tags
            })

        # 在返回中明确数据库路径
        db_path_msg = f"\n数据库文件: {Config.DATABASES_DIR / 'sources.db'}"

        return {
            "content": [{
                "type": "text",
                "text": f"找到 {len(result)} 个信源配置:\n" +
                       "\n".join([
                           f"- {s['name']} ({s['type']}): "
                           f"{s['docker_image']}, 成功次数: {s['success_count']}"
                           f"{fix_info}"
                           for s, fix_info in [(r, f", 修复: {r['fixes_count']}" if r['fixes_count'] > 0 else "") for r in result]
                       ]) +
                       db_path_msg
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
        "fixes_applied": {"type": "array", "items": {"type": "object"}, "description": "修复记录列表"},
        "output_directory_path": {"type": "string", "description": "代码输出目录路径，用于复用时参考"}
    }
)
async def database_save_agent(args: Dict[str, Any]) -> Dict[str, Any]:
    """保存智能体配置到数据库

    增强的参数解析：自动处理字符串格式的 JSON 参数
    """
    try:
        db = DatabaseFactory.get_agent_database()

        existing = db.find_by_name(args["name"])
        agent_id = existing.id if existing else str(uuid.uuid4())

        # 增强的参数解析 - 自动处理字符串格式的 JSON
        def parse_json_arg(value, expect_type=None):
            """自动解析字符串格式的 JSON 参数"""
            if value is None:
                if expect_type == "dict":
                    return {}
                elif expect_type == "list":
                    return []
                return value

            # 如果已经是正确类型，直接返回
            if expect_type == "dict" and isinstance(value, dict):
                return value
            if expect_type == "list" and isinstance(value, list):
                return value

            # 如果是字符串，尝试解析 JSON
            if isinstance(value, str):
                try:
                    parsed = json.loads(value)
                    return parsed
                except json.JSONDecodeError:
                    pass

            # 单值转为列表
            if expect_type == "list" and not isinstance(value, list):
                return [value]

            return value

        # 解析并转换参数
        dependencies = parse_json_arg(args.get("dependencies"), "list")
        source_ids = parse_json_arg(args.get("source_ids"), "list")
        fixes_applied_raw = parse_json_arg(args.get("fixes_applied"), "list")

        # 转换 server_port 为整数
        server_port = args.get("server_port", 0)
        if isinstance(server_port, str):
            try:
                server_port = int(server_port)
            except ValueError:
                server_port = 0

        config = AgentConfig(
            docker_image=args["docker_image"],
            server_port=server_port,
            dependencies=dependencies if isinstance(dependencies, list) else []
        )

        docker_config = None
        if "dockerfile_content" in args or "output_directory_path" in args:
            docker_config = DockerConfig(
                base_image=args["docker_image"],
                dockerfile_content=args.get("dockerfile_content"),
                output_directory_path=args.get("output_directory_path")
            )

        code_template = None
        if "main_code" in args or "output_directory_path" in args:
            code_template = CodeTemplate(
                main_code=args.get("main_code", ""),
                requirements=args.get("requirements", ""),
                additional_files={},
                output_directory_path=args.get("output_directory_path")
            )

        # 解析修复记录（使用已解析的 fixes_applied_raw）
        fixes_applied = []
        if fixes_applied_raw:
            for fix_data in fixes_applied_raw:
                fixes_applied.append(FixRecord(
                    issue=fix_data.get("issue", ""),
                    solution=fix_data.get("solution", ""),
                    file_path=fix_data.get("file_path"),
                    line_number=fix_data.get("line_number"),
                    original_code=fix_data.get("original_code"),
                    fixed_code=fix_data.get("fixed_code")
                ))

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
            source_ids=source_ids if isinstance(source_ids, list) else [],
            fixes_applied=fixes_applied,
            status=AgentStatus.ACTIVE,
            success_count=(existing.success_count + 1) if existing else 1,
            output_directory_path=args.get("output_directory_path")
        )

        saved_id = db.save(agent)

        fix_info = f"\n修复记录: {len(fixes_applied)} 条" if fixes_applied else ""
        path_info = f"\n代码路径: {args.get('output_directory_path')}" if args.get("output_directory_path") else ""

        # 在返回中明确数据库路径
        db_path_msg = f"\n数据库文件: {Config.DATABASES_DIR / 'agents.db'}"

        return {
            "content": [{
                "type": "text",
                "text": f"智能体配置已通过 MCP 工具保存: {args['name']} (ID: {saved_id})\n"
                       f"成功次数: {agent.success_count}"
                       f"{fix_info}{path_info}"
                       f"{db_path_msg}"
            }]
        }
    except Exception as e:
        import traceback
        error_details = f"{str(e)}\n{traceback.format_exc()}"
        return {
            "content": [{
                "type": "text",
                "text": f"保存失败: {str(e)}\n\n详细信息:\n{error_details}"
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
                "fixes_count": len(agent.fixes_applied),
                "status": agent.status.value,
                "output_directory": agent.output_directory_path,  # 新增
                "source_ids": agent.source_ids  # 新增：关联的信源
            })

        # 在返回中明确数据库路径
        db_path_msg = f"\n数据库文件: {Config.DATABASES_DIR / 'agents.db'}"

        return {
            "content": [{
                "type": "text",
                "text": f"找到 {len(result)} 个智能体配置:\n" +
                       "\n".join([
                           f"- {a['name']} ({a['framework']}): "
                           f"{a['docker_image']}, 成功次数: {a['success_count']}"
                           f"{', 修复: ' + str(a['fixes_count']) if a['fixes_count'] > 0 else ''}"
                           for a in result
                       ]) +
                       db_path_msg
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
            success_count=(existing.success_count + 1) if existing else 1  # 验证成功后增加计数
        )

        saved_id = db.save(admin_tool)

        # 在返回中明确数据库路径
        db_path_msg = f"\n数据库文件: {Config.DATABASES_DIR / 'admin_tools.db'}"

        return {
            "content": [{
                "type": "text",
                "text": f"管理工具配置已通过 MCP 工具保存: {args['name']} (ID: {saved_id})"
                       f"{db_path_msg}"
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
    {"database_type": {"type": "string", "enum": ["all", "sources", "agents", "admin_tools"]}
}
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
                {"name": s.name, "type": s.type.value, "success_count": s.success_count, "fixes_count": len(s.fixes_applied)}
                for s in sources
            ]

        if db_type in ["all", "agents"]:
            db = DatabaseFactory.get_agent_database()
            agents = db.list_all()
            result["agents"] = [
                {"name": a.name, "framework": a.framework.value, "success_count": a.success_count, "fixes_count": len(a.fixes_applied)}
                for a in agents
            ]

        if db_type in ["all", "admin_tools"]:
            db = DatabaseFactory.get_admin_tool_database()
            tools = db.list_all()
            result["admin_tools"] = [
                {"name": t.name, "type": t.type.value, "success_count": t.success_count}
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
                       f"  - 管理工具: {counts['admin_tools']} 条"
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
# 增量更新工具
# ================================

@tool(
    "database_increment_success",
    "递增指定配置的成功计数（用于智能保存阶段）",
    {
        "record_type": {"type": "string", "enum": ["source", "agent", "admin_tool"]},
        "name": {"type": "string"}
    }
)
async def database_increment_success(args: Dict[str, Any]) -> Dict[str, Any]:
    """递增指定配置的成功计数"""
    try:
        record_type = args["record_type"]
        name = args["name"]

        if record_type == "source":
            db = DatabaseFactory.get_source_database()
        elif record_type == "agent":
            db = DatabaseFactory.get_agent_database()
        elif record_type == "admin_tool":
            db = DatabaseFactory.get_admin_tool_database()
        else:
            return {
                "content": [{"type": "text", "text": f"无效的记录类型: {record_type}"}],
                "is_error": True
            }

        record = db.find_by_name(name)
        if not record:
            return {
                "content": [{"type": "text", "text": f"未找到 {record_type}: {name}"}],
                "is_error": True
            }

        # 直接执行 SQL 更新
        import sqlite3
        from agentforge import Config

        if record_type == "source":
            db_path = Config.DATABASES_DIR / "sources.db"
            table_name = "sources"
        elif record_type == "agent":
            db_path = Config.DATABASES_DIR / "agents.db"
            table_name = "agents"
        else:
            db_path = Config.DATABASES_DIR / "admin_tools.db"
            table_name = "admin_tools"

        with get_db_connection(db_path) as conn:
            conn.execute(
                f"UPDATE {table_name} SET success_count = success_count + 1, updated_at = ? WHERE name = ?",
                (datetime.now().isoformat(), name)
            )
            conn.commit()

        return {
            "content": [{
                "type": "text",
                "text": f"已递增 {record_type} {name} 的成功计数"
            }]
        }
    except Exception as e:
        return {
            "content": [{"type": "text", "text": f"操作失败: {str(e)}"}],
            "is_error": True
        }


@tool(
    "database_add_fixes",
    "追加修复记录到现有配置",
    {
        "record_type": {"type": "string", "enum": ["source", "agent", "admin_tool"]},
        "name": {"type": "string"},
        "fixes": {"type": "array", "items": {"type": "object"}},
    }
)
async def database_add_fixes(args: Dict[str, Any]) -> Dict[str, Any]:
    """追加新的修复记录到现有配置"""
    try:
        from agentforge import Config
        import sqlite3

        record_type = args["record_type"]
        name = args["name"]
        new_fixes = args.get("fixes", [])

        if record_type == "source":
            db_path = Config.DATABASES_DIR / "sources.db"
            table_name = "sources"
        elif record_type == "agent":
            db_path = Config.DATABASES_DIR / "agents.db"
            table_name = "agents"
        else:
            return {
                "content": [{"type": "text", "text": f"无效的记录类型: {record_type}"}],
                "is_error": True
            }

        # 查询现有记录
        with get_db_connection(db_path) as conn:
            cursor = conn.execute(
                f"SELECT fixes_applied_json FROM {table_name} WHERE name = ?", (name,)
            )
            row = cursor.fetchone()

        if not row:
            return {
                "content": [{"type": "text", "text": f"未找到 {record_type}: {name}"}],
                "is_error": True
            }

        # 解析现有修复记录
        existing_fixes_json = row[0]
        if existing_fixes_json:
            existing_fixes = json.loads(existing_fixes_json)
        else:
            existing_fixes = []

        # 添加新修复记录（基于 issue 字段去重）
        added_count = 0
        skipped_count = 0
        for fix_data in new_fixes:
            new_issue = fix_data.get("issue", "")
            if not new_issue:
                continue  # 跳过没有 issue 的记录

            # 检查是否已存在相同 issue 的记录
            is_duplicate = any(
                existing.issue == new_issue
                for existing in existing_fixes
            )

            if is_duplicate:
                skipped_count += 1
                continue  # 跳过重复记录

            # 添加新记录
            existing_fixes.append(FixRecord(
                issue=new_issue,
                solution=fix_data.get("solution", ""),
                file_path=fix_data.get("file_path"),
                line_number=fix_data.get("line_number"),
                original_code=fix_data.get("original_code"),
                fixed_code=fix_data.get("fixed_code")
            ))
            added_count += 1

        # 保存回数据库
        fixes_json = json.dumps([f.to_dict() for f in existing_fixes], ensure_ascii=False)

        with get_db_connection(db_path) as conn:
            conn.execute(
                f"UPDATE {table_name} SET fixes_applied_json = ?, updated_at = ? WHERE name = ?",
                (fixes_json, datetime.now().isoformat(), name)
            )
            conn.commit()

        # 构建返回消息
        msg_parts = []
        if added_count > 0:
            msg_parts.append(f"已添加 {added_count} 条新修复记录")
        if skipped_count > 0:
            msg_parts.append(f"跳过 {skipped_count} 条重复记录")

        return {
            "content": [{
                "type": "text",
                "text": f"{', '.join(msg_parts) if msg_parts else '无变更'}到 {record_type} {name}，总共 {len(existing_fixes)} 条记录"
            }]
        }
    except Exception as e:
        return {
            "content": [{"type": "text", "text": f"操作失败: {str(e)}"}],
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
            database_save_agent,
            database_query_agents,
            database_save_admin_tool,
            database_list_all,
            database_purge,
            database_increment_success,  # 新增
            database_add_fixes,           # 新增
        ]
    )
