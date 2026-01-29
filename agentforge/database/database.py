"""
AgentForge 数据库操作层
使用 SQLite 存储所有资源配置
"""

import sqlite3
import json
import uuid
from datetime import datetime
from pathlib import Path
from typing import List, Optional, Dict, Any
from contextlib import contextmanager

from agentforge.database.models import (
    Source, SourceType, AdminTool, Agent,
    DockerConfig, SourceConfig, AgentConfig, CodeTemplate,
    AgentFramework, AgentStatus, AdminToolType, FixRecord
)
from agentforge import Config


@contextmanager
def get_db_connection(db_path: Path):
    """获取数据库连接上下文管理器"""
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
    finally:
        conn.close()


class DatabaseManager:
    """数据库管理器基类"""

    def __init__(self, db_path: Path):
        self.db_path = db_path
        self._init_db()

    def _init_db(self):
        """初始化数据库表"""
        pass

    def _serialize_dict(self, data: Dict[str, Any]) -> str:
        """序列化字典为 JSON 字符串"""
        return json.dumps(data, ensure_ascii=False)

    def _deserialize_dict(self, data: str) -> Dict[str, Any]:
        """反序列化 JSON 字符串为字典"""
        if not data:
            return {}
        return json.loads(data)

    def _serialize_list(self, data: List[Any]) -> str:
        """序列化列表为 JSON 字符串"""
        return json.dumps(data, ensure_ascii=False)

    def _deserialize_list(self, data: str) -> List[Any]:
        """反序列化 JSON 字符串为列表"""
        if not data:
            return []
        return json.loads(data)


class SourceDatabase(DatabaseManager):
    """信源数据库"""

    def _init_db(self):
        """初始化信源数据库表"""
        with get_db_connection(self.db_path) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS sources (
                    id TEXT PRIMARY KEY,
                    name TEXT NOT NULL UNIQUE,
                    type TEXT NOT NULL,
                    description TEXT,
                    config_json TEXT NOT NULL,
                    docker_config_json TEXT,
                    tags_json TEXT,
                    fixes_applied_json TEXT,
                    success_count INTEGER DEFAULT 0,
                    created_at TEXT,
                    updated_at TEXT
                )
            """)
            conn.commit()

    def save(self, source: Source) -> str:
        """保存或更新信源配置"""
        now = datetime.now().isoformat()

        # 检查是否已存在
        existing = self.find_by_name(source.name)

        if existing:
            # 更新成功计数和修复记录
            with get_db_connection(self.db_path) as conn:
                # 合并修复记录
                all_fixes = existing.fixes_applied + source.fixes_applied
                fixes_json = self._serialize_list([f.to_dict() for f in all_fixes])

                conn.execute("""
                    UPDATE sources
                    SET success_count = success_count + 1,
                        fixes_applied_json = ?,
                        updated_at = ?
                    WHERE id = ?
                """, (fixes_json, now, existing.id))
                conn.commit()
            return existing.id

        # 新增
        with get_db_connection(self.db_path) as conn:
            config_dict = {
                "docker_image": source.config.docker_image,
                "version": source.config.version,
                "port": source.config.port,
                "environment": source.config.environment,
                "volumes": source.config.volumes,
                "healthcheck": source.config.healthcheck,
            }

            docker_config_dict = None
            if source.docker_config:
                docker_config_dict = {
                    "base_image": source.docker_config.base_image,
                    "dockerfile_content": source.docker_config.dockerfile_content,
                    "compose_config": source.docker_config.compose_config,
                    "environment": source.docker_config.environment,
                    "volumes": source.docker_config.volumes,
                    "ports": source.docker_config.ports,
                    "healthcheck": source.docker_config.healthcheck,
                    "output_directory_path": source.docker_config.output_directory_path,
                }

            fixes_json = self._serialize_list([f.to_dict() for f in source.fixes_applied])

            conn.execute("""
                INSERT INTO sources (
                    id, name, type, description, config_json,
                    docker_config_json, tags_json, fixes_applied_json,
                    success_count, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                source.id,
                source.name,
                source.type.value,
                source.description,
                self._serialize_dict(config_dict),
                self._serialize_dict(docker_config_dict) if docker_config_dict else None,
                self._serialize_list(source.tags),
                fixes_json,
                source.success_count,
                source.created_at.isoformat(),
                now
            ))
            conn.commit()

        return source.id

    def find_by_name(self, name: str) -> Optional[Source]:
        """根据名称查找信源"""
        with get_db_connection(self.db_path) as conn:
            cursor = conn.execute(
                "SELECT * FROM sources WHERE name = ?",
                (name,)
            )
            row = cursor.fetchone()

            if not row:
                return None

            return self._row_to_source(row)

    def find_by_type(self, source_type: str) -> Optional[Source]:
        """🆕 根据类型查找信源（按成功次数排序，返回最佳匹配）"""
        with get_db_connection(self.db_path) as conn:
            cursor = conn.execute(
                "SELECT * FROM sources WHERE type = ? ORDER BY success_count DESC LIMIT 1",
                (source_type,)
            )
            row = cursor.fetchone()

            if not row:
                return None

            return self._row_to_source(row)

    def find_all_by_type(self, source_type: str) -> List[Source]:
        """🆕 根据类型查找所有信源"""
        with get_db_connection(self.db_path) as conn:
            cursor = conn.execute(
                "SELECT * FROM sources WHERE type = ? ORDER BY success_count DESC",
                (source_type,)
            )
            rows = cursor.fetchall()

            return [self._row_to_source(row) for row in rows]

    def find_all_by_types(self, source_types: List[str]) -> List[Source]:
        """🆕 根据多个类型查找信源（用于 resource_check 阶段）"""
        if not source_types:
            return []

        placeholders = ",".join("?" * len(source_types))
        with get_db_connection(self.db_path) as conn:
            cursor = conn.execute(
                f"SELECT * FROM sources WHERE type IN ({placeholders}) ORDER BY success_count DESC",
                source_types
            )
            rows = cursor.fetchall()

            return [self._row_to_source(row) for row in rows]

    def query(
        self,
        source_type: Optional[str] = None,
        sort_by: str = "success_count",
        sort_order: str = "desc",
        limit: int = 10
    ) -> List[Source]:
        """查询信源配置"""
        order_clause = f"ORDER BY {sort_by} {sort_order.upper()}"
        limit_clause = f"LIMIT {limit}"

        params = []
        where_clause = ""
        if source_type:
            where_clause = "WHERE type = ?"
            params.append(source_type)

        with get_db_connection(self.db_path) as conn:
            cursor = conn.execute(
                f"SELECT * FROM sources {where_clause} {order_clause} {limit_clause}",
                params
            )
            rows = cursor.fetchall()

            return [self._row_to_source(row) for row in rows]

    def list_all(self) -> List[Source]:
        """列出所有信源"""
        with get_db_connection(self.db_path) as conn:
            cursor = conn.execute("SELECT * FROM sources")
            rows = cursor.fetchall()
            return [self._row_to_source(row) for row in rows]

    def delete(self, source_id: str) -> bool:
        """删除信源"""
        with get_db_connection(self.db_path) as conn:
            cursor = conn.execute(
                "DELETE FROM sources WHERE id = ?",
                (source_id,)
            )
            conn.commit()
            return cursor.rowcount > 0

    def purge(self) -> int:
        """清除所有信源"""
        with get_db_connection(self.db_path) as conn:
            cursor = conn.execute("DELETE FROM sources")
            conn.commit()
            return cursor.rowcount

    def _row_to_source(self, row: sqlite3.Row) -> Source:
        """将数据库行转换为 Source 对象"""
        config_dict = self._deserialize_dict(row["config_json"])
        config = SourceConfig(
            docker_image=config_dict["docker_image"],
            version=config_dict["version"],
            port=config_dict["port"],
            environment=config_dict.get("environment", {}),
            volumes=config_dict.get("volumes", []),
            healthcheck=config_dict.get("healthcheck")
        )

        docker_config = None
        if row["docker_config_json"]:
            docker_dict = self._deserialize_dict(row["docker_config_json"])
            docker_config = DockerConfig(
                base_image=docker_dict["base_image"],
                dockerfile_content=docker_dict.get("dockerfile_content"),
                compose_config=docker_dict.get("compose_config"),
                environment=docker_dict.get("environment", {}),
                volumes=docker_dict.get("volumes", []),
                ports=docker_dict.get("ports", []),
                healthcheck=docker_dict.get("healthcheck"),
                output_directory_path=docker_dict.get("output_directory_path")
            )

        # 解析修复记录
        fixes_applied = []
        if row["fixes_applied_json"]:
            fixes_data = self._deserialize_list(row["fixes_applied_json"])
            fixes_applied = [FixRecord.from_dict(f) for f in fixes_data]

        # 获取 output_directory_path (sqlite3.Row 需要特殊处理)
        try:
            output_dir = row["output_directory_path"]
        except IndexError:
            output_dir = None

        return Source(
            id=row["id"],
            name=row["name"],
            type=SourceType(row["type"]),
            description=row["description"],
            config=config,
            docker_config=docker_config,
            tags=self._deserialize_list(row["tags_json"]),
            fixes_applied=fixes_applied,
            success_count=row["success_count"],
            output_directory_path=output_dir,
            created_at=datetime.fromisoformat(row["created_at"]),
            updated_at=datetime.fromisoformat(row["updated_at"])
        )


class AgentDatabase(DatabaseManager):
    """智能体数据库"""

    def _init_db(self):
        """初始化智能体数据库表"""
        with get_db_connection(self.db_path) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS agents (
                    id TEXT PRIMARY KEY,
                    name TEXT NOT NULL UNIQUE,
                    framework TEXT NOT NULL,
                    description TEXT,
                    system_prompt TEXT,
                    test_prompt TEXT,
                    config_json TEXT NOT NULL,
                    docker_config_json TEXT,
                    code_template_json TEXT,
                    source_ids_json TEXT,
                    fixes_applied_json TEXT,
                    status TEXT,
                    workflow_id TEXT,
                    success_count INTEGER DEFAULT 0,
                    created_at TEXT,
                    updated_at TEXT
                )
            """)
            conn.commit()

    def save(self, agent: Agent) -> str:
        """保存或更新智能体配置"""
        now = datetime.now().isoformat()

        # 检查是否已存在
        existing = self.find_by_name(agent.name)

        if existing:
            # 更新成功计数和修复记录
            with get_db_connection(self.db_path) as conn:
                # 合并修复记录
                all_fixes = existing.fixes_applied + agent.fixes_applied
                fixes_json = self._serialize_list([f.to_dict() for f in all_fixes])

                conn.execute("""
                    UPDATE agents
                    SET success_count = success_count + 1,
                        fixes_applied_json = ?,
                        updated_at = ?
                    WHERE id = ?
                """, (fixes_json, now, existing.id))
                conn.commit()
            return existing.id

        # 新增
        with get_db_connection(self.db_path) as conn:
            config_dict = {
                "docker_image": agent.config.docker_image,
                "server_port": agent.config.server_port,
                "dependencies": agent.config.dependencies,
            }

            docker_config_dict = None
            if agent.docker_config:
                docker_config_dict = {
                    "base_image": agent.docker_config.base_image,
                    "dockerfile_content": agent.docker_config.dockerfile_content,
                    "compose_config": agent.docker_config.compose_config,
                }

            code_template_dict = None
            if agent.code_template:
                code_template_dict = {
                    "main_code": agent.code_template.main_code,
                    "requirements": agent.code_template.requirements,
                    "additional_files": agent.code_template.additional_files,
                    "output_directory_path": agent.code_template.output_directory_path,
                }

            fixes_json = self._serialize_list([f.to_dict() for f in agent.fixes_applied])

            conn.execute("""
                INSERT INTO agents (
                    id, name, framework, description, system_prompt, test_prompt,
                    config_json, docker_config_json, code_template_json,
                    source_ids_json, fixes_applied_json, status, workflow_id,
                    success_count, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                agent.id,
                agent.name,
                agent.framework.value,
                agent.description,
                agent.system_prompt,
                agent.test_prompt,
                self._serialize_dict(config_dict),
                self._serialize_dict(docker_config_dict) if docker_config_dict else None,
                self._serialize_dict(code_template_dict) if code_template_dict else None,
                self._serialize_list(agent.source_ids),
                fixes_json,
                agent.status.value,
                agent.workflow_id,
                agent.success_count,
                agent.created_at.isoformat(),
                now
            ))
            conn.commit()

        return agent.id

    def find_by_name(self, name: str) -> Optional[Agent]:
        """根据名称查找智能体"""
        with get_db_connection(self.db_path) as conn:
            cursor = conn.execute(
                "SELECT * FROM agents WHERE name = ?",
                (name,)
            )
            row = cursor.fetchone()

            if not row:
                return None

            return self._row_to_agent(row)

    def find_by_framework(self, framework: str) -> List[Agent]:
        """🆕 根据框架查找所有智能体（用于同框架参考）"""
        with get_db_connection(self.db_path) as conn:
            cursor = conn.execute(
                "SELECT * FROM agents WHERE framework = ? ORDER BY success_count DESC",
                (framework,)
            )
            rows = cursor.fetchall()

            return [self._row_to_agent(row) for row in rows]

    def find_by_sources(self, source_ids: List[str]) -> List[Agent]:
        """🆕 根据信源 ID 列表查找使用这些信源的智能体"""
        if not source_ids:
            return []

        # 查找 source_ids_json 中包含任一指定 ID 的智能体
        agents = []
        for agent in self.list_all():
            for sid in source_ids:
                if sid in agent.source_ids:
                    agents.append(agent)
                    break

        return agents

    def query(
        self,
        framework: Optional[str] = None,
        sort_by: str = "success_count",
        sort_order: str = "desc",
        limit: int = 10
    ) -> List[Agent]:
        """查询智能体配置"""
        order_clause = f"ORDER BY {sort_by} {sort_order.upper()}"
        limit_clause = f"LIMIT {limit}"

        params = []
        where_clause = ""
        if framework:
            where_clause = "WHERE framework = ?"
            params.append(framework)

        with get_db_connection(self.db_path) as conn:
            cursor = conn.execute(
                f"SELECT * FROM agents {where_clause} {order_clause} {limit_clause}",
                params
            )
            rows = cursor.fetchall()

            return [self._row_to_agent(row) for row in rows]

    def list_all(self) -> List[Agent]:
        """列出所有智能体"""
        with get_db_connection(self.db_path) as conn:
            cursor = conn.execute("SELECT * FROM agents")
            rows = cursor.fetchall()
            return [self._row_to_agent(row) for row in rows]

    def delete(self, agent_id: str) -> bool:
        """删除智能体"""
        with get_db_connection(self.db_path) as conn:
            cursor = conn.execute(
                "DELETE FROM agents WHERE id = ?",
                (agent_id,)
            )
            conn.commit()
            return cursor.rowcount > 0

    def purge(self) -> int:
        """清除所有智能体"""
        with get_db_connection(self.db_path) as conn:
            cursor = conn.execute("DELETE FROM agents")
            conn.commit()
            return cursor.rowcount

    def _row_to_agent(self, row: sqlite3.Row) -> Agent:
        """将数据库行转换为 Agent 对象"""
        config_dict = self._deserialize_dict(row["config_json"])
        config = AgentConfig(
            docker_image=config_dict["docker_image"],
            server_port=config_dict["server_port"],
            dependencies=config_dict.get("dependencies", []),
        )

        docker_config = None
        if row["docker_config_json"]:
            docker_dict = self._deserialize_dict(row["docker_config_json"])
            docker_config = DockerConfig(
                base_image=docker_dict["base_image"],
                dockerfile_content=docker_dict.get("dockerfile_content"),
                compose_config=docker_dict.get("compose_config"),
            )

        code_template = None
        if row["code_template_json"]:
            template_dict = self._deserialize_dict(row["code_template_json"])
            code_template = CodeTemplate(
                main_code=template_dict["main_code"],
                requirements=template_dict["requirements"],
                additional_files=template_dict.get("additional_files", {}),
                output_directory_path=template_dict.get("output_directory_path")
            )

        # 解析修复记录
        fixes_applied = []
        if row["fixes_applied_json"]:
            fixes_data = self._deserialize_list(row["fixes_applied_json"])
            fixes_applied = [FixRecord.from_dict(f) for f in fixes_data]

        # 获取 output_directory_path (sqlite3.Row 需要特殊处理)
        try:
            output_dir = row["output_directory_path"]
        except IndexError:
            output_dir = None

        return Agent(
            id=row["id"],
            name=row["name"],
            framework=AgentFramework(row["framework"]),
            description=row["description"],
            system_prompt=row["system_prompt"],
            test_prompt=row["test_prompt"],
            config=config,
            docker_config=docker_config,
            code_template=code_template,
            source_ids=self._deserialize_list(row["source_ids_json"]),
            fixes_applied=fixes_applied,
            status=AgentStatus(row["status"]),
            workflow_id=row["workflow_id"],
            success_count=row["success_count"],
            output_directory_path=output_dir,
            created_at=datetime.fromisoformat(row["created_at"]),
            updated_at=datetime.fromisoformat(row["updated_at"])
        )


class AdminToolDatabase(DatabaseManager):
    """管理工具数据库"""

    def _init_db(self):
        """初始化管理工具数据库表"""
        with get_db_connection(self.db_path) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS admin_tools (
                    id TEXT PRIMARY KEY,
                    name TEXT NOT NULL UNIQUE,
                    type TEXT NOT NULL,
                    description TEXT,
                    source_id TEXT,
                    config_json TEXT,
                    docker_config_json TEXT,
                    access_url TEXT,
                    success_count INTEGER DEFAULT 0,
                    created_at TEXT,
                    updated_at TEXT
                )
            """)
            conn.commit()

    def save(self, admin_tool: AdminTool) -> str:
        """保存或更新管理工具配置"""
        now = datetime.now().isoformat()

        existing = self.find_by_name(admin_tool.name)

        if existing:
            with get_db_connection(self.db_path) as conn:
                conn.execute("""
                    UPDATE admin_tools
                    SET success_count = success_count + 1,
                        updated_at = ?
                    WHERE id = ?
                """, (now, existing.id))
                conn.commit()
            return existing.id

        with get_db_connection(self.db_path) as conn:
            docker_config_dict = None
            if admin_tool.docker_config:
                docker_config_dict = {
                    "base_image": admin_tool.docker_config.base_image,
                    "dockerfile_content": admin_tool.docker_config.dockerfile_content,
                    "compose_config": admin_tool.docker_config.compose_config,
                }

            conn.execute("""
                INSERT INTO admin_tools (
                    id, name, type, description, source_id,
                    config_json, docker_config_json, access_url,
                    success_count, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                admin_tool.id,
                admin_tool.name,
                admin_tool.type.value,
                admin_tool.description,
                admin_tool.source_id,
                self._serialize_dict(admin_tool.config),
                self._serialize_dict(docker_config_dict) if docker_config_dict else None,
                admin_tool.access_url,
                admin_tool.success_count,
                admin_tool.created_at.isoformat(),
                now
            ))
            conn.commit()

        return admin_tool.id

    def find_by_name(self, name: str) -> Optional[AdminTool]:
        """根据名称查找管理工具"""
        with get_db_connection(self.db_path) as conn:
            cursor = conn.execute(
                "SELECT * FROM admin_tools WHERE name = ?",
                (name,)
            )
            row = cursor.fetchone()

            if not row:
                return None

            return self._row_to_admin_tool(row)

    def find_by_source_id(self, source_id: str) -> List[AdminTool]:
        """🆕 根据信源 ID 查找关联的管理工具（用于部分匹配场景）"""
        with get_db_connection(self.db_path) as conn:
            cursor = conn.execute(
                "SELECT * FROM admin_tools WHERE source_id = ? ORDER BY success_count DESC",
                (source_id,)
            )
            rows = cursor.fetchall()

            return [self._row_to_admin_tool(row) for row in rows]

    def find_by_source_ids(self, source_ids: List[str]) -> List[AdminTool]:
        """🆕 根据多个信源 ID 查找所有关联的管理工具"""
        if not source_ids:
            return []

        placeholders = ",".join("?" * len(source_ids))
        with get_db_connection(self.db_path) as conn:
            cursor = conn.execute(
                f"SELECT * FROM admin_tools WHERE source_id IN ({placeholders}) ORDER BY success_count DESC",
                source_ids
            )
            rows = cursor.fetchall()

            return [self._row_to_admin_tool(row) for row in rows]

    def find_all_by_type(self, tool_type: str) -> List[AdminTool]:
        """🆕 根据类型查找所有管理工具"""
        with get_db_connection(self.db_path) as conn:
            cursor = conn.execute(
                "SELECT * FROM admin_tools WHERE type = ? ORDER BY success_count DESC",
                (tool_type,)
            )
            rows = cursor.fetchall()

            return [self._row_to_admin_tool(row) for row in rows]

    def list_all(self) -> List[AdminTool]:
        """列出所有管理工具"""
        with get_db_connection(self.db_path) as conn:
            cursor = conn.execute("SELECT * FROM admin_tools")
            rows = cursor.fetchall()
            return [self._row_to_admin_tool(row) for row in rows]

    def delete(self, tool_id: str) -> bool:
        """删除管理工具"""
        with get_db_connection(self.db_path) as conn:
            cursor = conn.execute(
                "DELETE FROM admin_tools WHERE id = ?",
                (tool_id,)
            )
            conn.commit()
            return cursor.rowcount > 0

    def purge(self) -> int:
        """清除所有管理工具"""
        with get_db_connection(self.db_path) as conn:
            cursor = conn.execute("DELETE FROM admin_tools")
            conn.commit()
            return cursor.rowcount

    def _row_to_admin_tool(self, row: sqlite3.Row) -> AdminTool:
        """将数据库行转换为 AdminTool 对象"""
        docker_config = None
        if row["docker_config_json"]:
            docker_dict = self._deserialize_dict(row["docker_config_json"])
            # 🔧 安全地获取 base_image，可能存储在 compose_config 中
            base_image = docker_dict.get("base_image")
            if not base_image and docker_dict.get("compose_config"):
                # 尝试从 compose_config.services 中提取镜像
                compose_config = docker_dict.get("compose_config", {})
                if isinstance(compose_config, dict) and "services" in compose_config:
                    services = compose_config["services"]
                    if services:
                        first_service = next(iter(services.values()))
                        base_image = first_service.get("image") if isinstance(first_service, dict) else None

            docker_config = DockerConfig(
                base_image=base_image or "unknown",  # 提供默认值
                dockerfile_content=docker_dict.get("dockerfile_content"),
                compose_config=docker_dict.get("compose_config"),
            )

        return AdminTool(
            id=row["id"],
            name=row["name"],
            type=AdminToolType(row["type"]),
            description=row["description"],
            source_id=row["source_id"],
            config=self._deserialize_dict(row["config_json"]),
            docker_config=docker_config,
            access_url=row["access_url"],
            success_count=row["success_count"],
            created_at=datetime.fromisoformat(row["created_at"]),
            updated_at=datetime.fromisoformat(row["updated_at"])
        )


# ================================
# 数据库工厂
# ================================

class DatabaseFactory:
    """数据库工厂类"""

    @staticmethod
    def get_source_database() -> SourceDatabase:
        """获取信源数据库实例"""
        db_path = Config.DATABASES_DIR / "sources.db"
        return SourceDatabase(db_path)

    @staticmethod
    def get_agent_database() -> AgentDatabase:
        """获取智能体数据库实例"""
        db_path = Config.DATABASES_DIR / "agents.db"
        return AgentDatabase(db_path)

    @staticmethod
    def get_admin_tool_database() -> AdminToolDatabase:
        """获取管理工具数据库实例"""
        db_path = Config.DATABASES_DIR / "admin_tools.db"
        return AdminToolDatabase(db_path)

    @staticmethod
    def purge_all() -> Dict[str, int]:
        """清除所有数据库"""
        return {
            "sources": DatabaseFactory.get_source_database().purge(),
            "agents": DatabaseFactory.get_agent_database().purge(),
            "admin_tools": DatabaseFactory.get_admin_tool_database().purge(),
        }
