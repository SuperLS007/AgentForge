"""
AgentForge - 智能体自动化部署框架
通过自然语言输入自动创建和部署 AI 智能体
"""

__version__ = "0.1.0"
__author__ = "AgentForge Team"

import os
import sys
from pathlib import Path
from dotenv import load_dotenv

# 加载环境变量
load_dotenv()

# 项目根目录
PROJECT_ROOT = Path(__file__).parent.parent


class Config:
    """全局配置类"""

    # 项目根目录
    PROJECT_ROOT = PROJECT_ROOT

    # API 配置
    ANTHROPIC_BASE_URL = os.getenv(
        "ANTHROPIC_BASE_URL",
        "https://open.bigmodel.cn/api/anthropic"
    )
    ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "")
    ANTHROPIC_AUTH_TOKEN = os.getenv("ANTHROPIC_AUTH_TOKEN", ANTHROPIC_API_KEY)

    # 模型配置
    AGENTFORGE_MODEL = os.getenv("AGENTFORGE_MODEL", "glm-4.7")

    # 生成的智能体 API 配置
    API_BASE = os.getenv("API_BASE", "https://openrouter.ai/api/v1")
    API_KEY = os.getenv("API_KEY", "")
    MODEL_NAME = os.getenv("MODEL_NAME", "meta-llama/llama-3.1-70b-instruct")

    # 目录配置
    DATA_DIR = PROJECT_ROOT / "data"
    DATABASES_DIR = DATA_DIR / "databases"
    LOGS_DIR = DATA_DIR / "logs"
    OUTPUT_DIR = DATA_DIR / "output"
    TEMPLATES_DIR = PROJECT_ROOT / "templates"
    SKILLS_DIR = PROJECT_ROOT / ".claude" / "skills"

    # MCP 配置文件路径
    MCP_JSON_PATH = PROJECT_ROOT / ".mcp.json"

    # Docker 配置
    CONTAINER_NETWORK = os.getenv("AGENTFORGE_CONTAINER_NETWORK", "agentforge-network")

    # 日志配置
    LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")

    # 验证配置
    MAX_VALIDATION_RETRIES = int(os.getenv("MAX_VALIDATION_RETRIES", "3"))
    VALIDATION_TIMEOUT = int(os.getenv("VALIDATION_TIMEOUT", "120"))

    # 支持的框架
    SUPPORTED_FRAMEWORKS = ["langchain", "openhands"]

    # 支持的信源类型
    SUPPORTED_SOURCE_TYPES = [
        "postgresql", "mysql", "mongodb", "redis",
        "qdrant", "chroma", "kafka", "rabbitmq",
        "memcached", "rest_api", "graphql_api",
        "file_system", "custom"
    ]

    @classmethod
    def validate(cls) -> bool:
        """验证配置是否完整"""
        if not cls.ANTHROPIC_API_KEY:
            raise ValueError("ANTHROPIC_API_KEY 环境变量未设置")
        return True


# 导出核心类
from agentforge.core.agent import AgentForgeAgent
from agentforge.database.models import (
    Source, AdminTool, Agent,
    SourceType, AdminToolType, AgentFramework, AgentStatus,
    FixRecord
)
from agentforge.mcp_servers import (
    create_docker_mcp_server,
    create_database_mcp_server
)

__all__ = [
    "Config",
    "AgentForgeAgent",
    "Source",
    "AdminTool",
    "Agent",
    "SourceType",
    "AdminToolType",
    "AgentFramework",
    "AgentStatus",
    "FixRecord",
    "create_docker_mcp_server",
    "create_database_mcp_server",
]
