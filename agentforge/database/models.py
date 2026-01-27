"""
AgentForge 数据模型
定义所有实体的数据结构
"""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Optional, Dict, Any, List
from pathlib import Path


# ================================
# 枚举类型
# ================================

class SourceType(str, Enum):
    """信源类型枚举"""
    POSTGRESQL = "postgresql"
    MYSQL = "mysql"
    MONGODB = "mongodb"
    REDIS = "redis"
    QDRANT = "qdrant"
    CHROMA = "chroma"
    KAFKA = "kafka"
    RABBITMQ = "rabbitmq"
    MEMCACHED = "memcached"
    REST_API = "rest_api"
    GRAPHQL_API = "graphql_api"
    FILE_SYSTEM = "file_system"
    CUSTOM = "custom"


class AdminToolType(str, Enum):
    """管理工具类型枚举"""
    WEB_CONSOLE = "web_console"
    CLI = "cli"
    API = "api"
    CUSTOM = "custom"


class AgentFramework(str, Enum):
    """智能体框架枚举"""
    LANGCHAIN = "langchain"
    OPENHANDS = "openhands"
    CUSTOM = "custom"


class AgentStatus(str, Enum):
    """智能体状态枚举"""
    CREATING = "creating"
    ACTIVE = "active"
    INACTIVE = "inactive"
    FAILED = "failed"


# ================================
# 数据模型
# ================================

@dataclass
class DockerConfig:
    """Docker 配置"""
    base_image: str
    dockerfile_content: Optional[str] = None
    compose_config: Optional[Dict[str, Any]] = None
    environment: Dict[str, str] = field(default_factory=dict)
    volumes: List[str] = field(default_factory=list)
    ports: List[str] = field(default_factory=list)
    healthcheck: Optional[Dict[str, Any]] = None


@dataclass
class SourceConfig:
    """信源配置"""
    docker_image: str
    version: str
    port: int
    environment: Dict[str, str] = field(default_factory=dict)
    volumes: List[str] = field(default_factory=list)
    healthcheck: Optional[Dict[str, Any]] = None


@dataclass
class Source:
    """信源实体"""
    id: str
    name: str
    type: SourceType
    description: str
    config: SourceConfig
    docker_config: Optional[DockerConfig] = None
    tags: List[str] = field(default_factory=list)
    success_count: int = 0
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)


@dataclass
class AdminTool:
    """管理工具实体"""
    id: str
    name: str
    type: AdminToolType
    description: str
    source_id: Optional[str] = None
    config: Dict[str, Any] = field(default_factory=dict)
    docker_config: Optional[DockerConfig] = None
    access_url: Optional[str] = None
    success_count: int = 0
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)


@dataclass
class AgentToolConfig:
    """智能体工具配置"""
    dependencies: List[str] = field(default_factory=list)
    config_template: Dict[str, Any] = field(default_factory=dict)


@dataclass
class AgentTool:
    """智能体工具实体"""
    id: str
    name: str
    description: str
    tool_type: str
    source_id: Optional[str] = None
    config: AgentToolConfig = field(default_factory=AgentToolConfig)
    source_code_path: Optional[str] = None
    success_count: int = 0
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)


@dataclass
class AgentConfig:
    """智能体配置"""
    docker_image: str
    server_port: int
    dependencies: List[str] = field(default_factory=list)


@dataclass
class CodeTemplate:
    """代码模板"""
    main_code: str
    requirements: str
    additional_files: Dict[str, str] = field(default_factory=dict)


@dataclass
class Agent:
    """智能体实体"""
    id: str
    name: str
    framework: AgentFramework
    description: str
    system_prompt: str
    test_prompt: str
    config: AgentConfig
    docker_config: Optional[DockerConfig] = None
    code_template: Optional[CodeTemplate] = None
    source_ids: List[str] = field(default_factory=list)
    tool_ids: List[str] = field(default_factory=list)
    status: AgentStatus = AgentStatus.CREATING
    workflow_id: Optional[str] = None
    success_count: int = 0
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)


@dataclass
class WorkflowContext:
    """工作流上下文"""
    workflow_id: str
    user_input: str
    intent_analysis: Optional[Dict[str, Any]] = None
    resource_check: Optional[Dict[str, Any]] = None
    resource_build: Optional[Dict[str, Any]] = None
    validation: Optional[Dict[str, Any]] = None
    save_library: Optional[Dict[str, Any]] = None
    current_stage: str = "intent_analysis"
    stages_completed: List[str] = field(default_factory=list)
    stages_failed: List[str] = field(default_factory=list)
    error_message: Optional[str] = None
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)


# ================================
# 意图分析结果
# ================================

@dataclass
class IntentAnalysisResult:
    """意图分析结果"""
    is_relevant: bool
    agent_type: Optional[str] = None
    required_sources: List[str] = field(default_factory=list)
    framework_preference: str = "auto"
    description: Optional[str] = None
    confidence: float = 0.0
    rejection_reason: Optional[str] = None
    extracted_info: Dict[str, Any] = field(default_factory=dict)


# ================================
# 资源检查结果
# ================================

@dataclass
class ResourceConfig:
    """资源配置"""
    type: str  # 信源类型：redis, postgresql等
    name: str  # 信源名称
    config: Dict[str, Any] = field(default_factory=dict)  # 配置信息
    docker_image: Optional[str] = None
    version: Optional[str] = None
    port: Optional[int] = None
    from_database: bool = False  # 是否来自数据库
    success_count: int = 0


@dataclass
class ResourceCheckResult:
    """资源检查结果"""
    sources: List[ResourceConfig] = field(default_factory=list)
    agent: Optional[Dict[str, Any]] = None
    admin_tools: List[Dict[str, Any]] = field(default_factory=list)
    agent_tools: List[Dict[str, Any]] = field(default_factory=list)
    framework: str = "langchain"  # 智能体使用的框架
    search_results: List[str] = field(default_factory=list)  # 搜索结果列表


# ================================
# 构建结果
# ================================

@dataclass
class BuildResult:
    """构建结果"""
    docker_compose_path: Optional[str] = None
    sources_built: List[Dict[str, Any]] = field(default_factory=list)
    admin_tools_built: List[Dict[str, Any]] = field(default_factory=list)
    agent_built: Optional[Dict[str, Any]] = None
    agent_tools_built: List[Dict[str, Any]] = field(default_factory=list)
    output_directory: Optional[str] = None


# ================================
# 验证结果
# ================================

@dataclass
class TestResult:
    """测试结果"""
    test_name: str
    input: str
    output: str
    passed: bool
    error: Optional[str] = None


@dataclass
class ValidationResult:
    """验证结果"""
    success: bool
    attempts: int = 0
    test_results: List[str] = field(default_factory=list)
    issues_fixed: List[str] = field(default_factory=list)
    container_logs: Optional[str] = None
    confidence: float = 0.0
    agent_test_input: Optional[str] = None  # 部署的智能体接收到的测试输入
    agent_test_output: Optional[str] = None  # 部署的智能体返回的原始输出


# ================================
# 保存结果
# ================================

@dataclass
class SavedItem:
    """已保存项"""
    type: str  # "source", "agent", "admin_tool", "agent_tool"
    id: str
    name: str


@dataclass
class SaveLibraryResult:
    """保存到资源库结果"""
    saved: bool
    items: List[SavedItem] = field(default_factory=list)
    timestamp: datetime = field(default_factory=datetime.now)
