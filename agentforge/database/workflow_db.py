"""
工作流状态数据库
用于保存工作流的中间状态，支持断点续传功能
"""

import json
import sqlite3
from dataclasses import dataclass, field, asdict
from datetime import datetime
from pathlib import Path
from typing import Optional, List, Dict, Any

from agentforge import Config


def safe_json_dumps(obj: Any, ensure_ascii: bool = False) -> str:
    """
    安全的 JSON 序列化，处理 datetime 等不可序列化的对象
    """
    def serialize(obj):
        if isinstance(obj, datetime):
            return obj.isoformat()
        elif hasattr(obj, '__dict__'):
            return obj.__dict__
        elif hasattr(obj, 'model_dump'):
            return obj.model_dump()
        elif isinstance(obj, (list, tuple)):
            return [serialize(item) for item in obj]
        elif isinstance(obj, dict):
            return {k: serialize(v) for k, v in obj.items()}
        else:
            return obj

    return json.dumps(serialize(obj), ensure_ascii=ensure_ascii)


@dataclass
class WorkflowSnapshot:
    """工作流快照"""
    workflow_id: str
    user_input: str
    current_stage: str
    stages_completed: List[str]
    stages_failed: List[str]
    error_message: Optional[str] = None
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)

    # 阶段数据（用于恢复）
    intent_analysis: Optional[Dict[str, Any]] = None
    resource_check: Optional[Dict[str, Any]] = None
    resource_build: Optional[Dict[str, Any]] = None
    validation: Optional[Dict[str, Any]] = None

    # 输出目录
    output_directory: Optional[str] = None


class WorkflowDatabase:
    """工作流状态数据库"""

    def __init__(self, db_path: Optional[Path] = None):
        self.db_path = db_path or Config.DATA_DIR / "databases" / "workflows.db"
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _init_db(self):
        """初始化数据库表"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS workflow_snapshots (
                workflow_id TEXT PRIMARY KEY,
                user_input TEXT NOT NULL,
                current_stage TEXT NOT NULL,
                stages_completed TEXT,  -- JSON array
                stages_failed TEXT,      -- JSON array
                error_message TEXT,
                created_at TEXT,
                updated_at TEXT,
                intent_analysis TEXT,    -- JSON
                resource_check TEXT,     -- JSON
                resource_build TEXT,     -- JSON
                validation TEXT,         -- JSON
                output_directory TEXT
            )
        """)

        conn.commit()
        conn.close()

    def save_snapshot(self, snapshot: WorkflowSnapshot) -> bool:
        """保存工作流快照"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()

            cursor.execute("""
                INSERT OR REPLACE INTO workflow_snapshots
                (workflow_id, user_input, current_stage, stages_completed, stages_failed,
                 error_message, created_at, updated_at, intent_analysis, resource_check,
                 resource_build, validation, output_directory)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                snapshot.workflow_id,
                snapshot.user_input,
                snapshot.current_stage,
                safe_json_dumps(snapshot.stages_completed, ensure_ascii=False),
                safe_json_dumps(snapshot.stages_failed, ensure_ascii=False),
                snapshot.error_message,
                snapshot.created_at.isoformat(),
                snapshot.updated_at.isoformat(),
                safe_json_dumps(snapshot.intent_analysis, ensure_ascii=False) if snapshot.intent_analysis else None,
                safe_json_dumps(snapshot.resource_check, ensure_ascii=False) if snapshot.resource_check else None,
                safe_json_dumps(snapshot.resource_build, ensure_ascii=False) if snapshot.resource_build else None,
                safe_json_dumps(snapshot.validation, ensure_ascii=False) if snapshot.validation else None,
                snapshot.output_directory
            ))

            conn.commit()
            conn.close()
            return True
        except Exception as e:
            print(f"保存工作流快照失败: {e}")
            return False

    def get_snapshot(self, workflow_id: str) -> Optional[WorkflowSnapshot]:
        """获取工作流快照"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()

            cursor.execute("""
                SELECT workflow_id, user_input, current_stage, stages_completed, stages_failed,
                       error_message, created_at, updated_at, intent_analysis, resource_check,
                       resource_build, validation, output_directory
                FROM workflow_snapshots
                WHERE workflow_id = ?
            """, (workflow_id,))

            row = cursor.fetchone()
            conn.close()

            if not row:
                return None

            return WorkflowSnapshot(
                workflow_id=row[0],
                user_input=row[1],
                current_stage=row[2],
                stages_completed=json.loads(row[3]) if row[3] else [],
                stages_failed=json.loads(row[4]) if row[4] else [],
                error_message=row[5],
                created_at=datetime.fromisoformat(row[6]),
                updated_at=datetime.fromisoformat(row[7]),
                intent_analysis=json.loads(row[8]) if row[8] else None,
                resource_check=json.loads(row[9]) if row[9] else None,
                resource_build=json.loads(row[10]) if row[10] else None,
                validation=json.loads(row[11]) if row[11] else None,
                output_directory=row[12]
            )
        except Exception as e:
            print(f"获取工作流快照失败: {e}")
            return None

    def list_snapshots(self, limit: int = 50) -> List[WorkflowSnapshot]:
        """列出所有工作流快照"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()

            cursor.execute("""
                SELECT workflow_id, user_input, current_stage, stages_completed, stages_failed,
                       error_message, created_at, updated_at
                FROM workflow_snapshots
                ORDER BY updated_at DESC
                LIMIT ?
            """, (limit,))

            rows = cursor.fetchall()
            conn.close()

            return [
                WorkflowSnapshot(
                    workflow_id=row[0],
                    user_input=row[1],
                    current_stage=row[2],
                    stages_completed=json.loads(row[3]) if row[3] else [],
                    stages_failed=json.loads(row[4]) if row[4] else [],
                    error_message=row[5],
                    created_at=datetime.fromisoformat(row[6]),
                    updated_at=datetime.fromisoformat(row[7]),
                    intent_analysis=None,
                    resource_check=None,
                    resource_build=None,
                    validation=None,
                    output_directory=None
                )
                for row in rows
            ]
        except Exception as e:
            print(f"列出工作流快照失败: {e}")
            return []

    def delete_snapshot(self, workflow_id: str) -> bool:
        """删除工作流快照"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()

            cursor.execute("DELETE FROM workflow_snapshots WHERE workflow_id = ?", (workflow_id,))

            conn.commit()
            conn.close()
            return True
        except Exception as e:
            print(f"删除工作流快照失败: {e}")
            return False

    def purge(self) -> int:
        """清空所有快照"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()

            cursor.execute("SELECT COUNT(*) FROM workflow_snapshots")
            count = cursor.fetchone()[0]

            cursor.execute("DELETE FROM workflow_snapshots")

            conn.commit()
            conn.close()
            return count
        except Exception as e:
            print(f"清空工作流快照失败: {e}")
            return 0


# 工厂函数
_workflow_db_instance = None


def get_workflow_database() -> WorkflowDatabase:
    """获取工作流数据库单例"""
    global _workflow_db_instance
    if _workflow_db_instance is None:
        _workflow_db_instance = WorkflowDatabase()
    return _workflow_db_instance
