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
# 修复记录
# ================================

@dataclass
class FixRecord:
    """问题修复记录 - 记录验证阶段发现和修复的问题"""
    issue: str                    # 问题描述
    solution: str                 # 解决方案
    file_path: Optional[str] = None    # 修改的文件路径
    line_number: Optional[int] = None  # 修改的行号
    original_code: Optional[str] = None  # 原始代码
    fixed_code: Optional[str] = None     # 修复后的代码
    timestamp: datetime = field(default_factory=datetime.now)

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            "issue": self.issue,
            "solution": self.solution,
            "file_path": self.file_path,
            "line_number": self.line_number,
            "original_code": self.original_code,
            "fixed_code": self.fixed_code,
            "timestamp": self.timestamp.isoformat()
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "FixRecord":
        """从字典创建"""
        return cls(
            issue=data["issue"],
            solution=data["solution"],
            file_path=data.get("file_path"),
            line_number=data.get("line_number"),
            original_code=data.get("original_code"),
            fixed_code=data.get("fixed_code"),
            timestamp=datetime.fromisoformat(data.get("timestamp", datetime.now().isoformat()))
        )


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
    output_directory_path: Optional[str] = None  # 代码输出目录路径，用于复用时参考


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
    fixes_applied: List[FixRecord] = field(default_factory=list)  # 验证阶段修复的问题
    success_count: int = 0
    output_directory_path: Optional[str] = None  # 代码输出目录路径，用于复用时参考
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
    output_directory_path: Optional[str] = None  # 代码输出目录路径，用于复用时参考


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
    fixes_applied: List[FixRecord] = field(default_factory=list)  # 验证阶段修复的问题
    status: AgentStatus = AgentStatus.CREATING
    workflow_id: Optional[str] = None
    success_count: int = 0
    output_directory_path: Optional[str] = None  # 代码输出目录路径，用于复用时参考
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
class SourceMatchInfo:
    """信源匹配信息"""
    matched_count: int = 0  # 匹配到的信源数量
    total_required: int = 0  # 需要的信源总数
    matched_names: List[str] = field(default_factory=list)  # 匹配到的信源名称列表


@dataclass
class FrameworkMatchInfo:
    """框架匹配信息"""
    matched: bool = False  # 是否匹配到框架
    framework_name: Optional[str] = None  # 匹配的框架名称


@dataclass
class AdminToolsMatchInfo:
    """管理工具匹配信息"""
    matched_count: int = 0  # 匹配到的管理工具数量
    available_count: int = 0  # 可用的管理工具总数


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
    output_directory: Optional[str] = None  # 代码输出目录路径，用于复用时参考
    fixes_count: int = 0  # 修复记录数量
    fixes_applied: List[FixRecord] = field(default_factory=list)  # 🆕 修复记录详情，供 build 阶段学习
    id: Optional[str] = None  # 🆕 信源 ID，用于查找关联的管理工具
    matched: bool = False  # 🆕 是否从数据库匹配到


@dataclass
class AdminToolConfig:  # 🆕 新增：管理工具配置（用于参考）
    """管理工具配置（用于资源检查阶段传递参考信息）"""
    name: str
    type: str  # AdminToolType enum value
    docker_image: Optional[str] = None
    from_database: bool = False
    success_count: int = 0
    output_directory: Optional[str] = None  # 代码输出目录路径
    source_id: Optional[str] = None  # 关联的信源 ID
    access_url: Optional[str] = None  # 访问地址
    description: Optional[str] = None
    matched: bool = False  # 🆕 是否从数据库匹配到


@dataclass
class ResourceCheckResult:
    """资源检查结果"""
    sources: List[ResourceConfig] = field(default_factory=list)
    agents: List[Dict[str, Any]] = field(default_factory=list)  # 🆕 改为数组，支持多个参考智能体
    admin_tools: List[AdminToolConfig] = field(default_factory=list)  # 🆕 改为明确类型
    framework: str = "langchain"  # 智能体使用的框架
    search_results: List[str] = field(default_factory=list)  # 搜索结果列表
    match_type: str = "none"  # 🆕 匹配类型: full=完全匹配, partial=部分匹配, none=无匹配
    same_framework_agents: List[Dict[str, Any]] = field(default_factory=list)  # 🆕 同框架参考智能体（即使信源不同也可参考架构）
    # 🆕 新增：分别匹配信息
    sources_match_info: Optional[SourceMatchInfo] = None
    framework_match_info: Optional[FrameworkMatchInfo] = None
    admin_tools_match_info: Optional[AdminToolsMatchInfo] = None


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
    fix_records: List[FixRecord] = field(default_factory=list)  # 修复记录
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
    type: str  # "source", "agent", "admin_tool"
    id: str
    name: str


@dataclass
class SaveLibraryResult:
    """保存到资源库结果"""
    saved: bool
    items: List[SavedItem] = field(default_factory=list)
    timestamp: datetime = field(default_factory=datetime.now)
