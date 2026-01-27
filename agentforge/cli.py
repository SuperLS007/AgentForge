"""
AgentForge CLI
命令行入口
"""

import asyncio
import sys
from pathlib import Path
from typing import Optional

import click

from agentforge import Config
from agentforge.workflow.engine import WorkflowEngine
from agentforge.database.database import DatabaseFactory
from agentforge.utils.logger import LogQuery


@click.group()
@click.version_option(version="0.1.0", prog_name="agentforge")
@click.option('--verbose', '-v', is_flag=True, help='启用详细输出')
def cli(verbose: bool):
    """AgentForge - 智能体自动化部署框架

    通过自然语言输入自动创建和部署 AI 智能体
    """
    if verbose:
        import logging
        logging.getLogger("agentforge").setLevel(logging.DEBUG)


@cli.command()
@click.option('--prompt', '-p', required=True, help='自然语言描述的智能体需求')
@click.option('--validation-mode', type=click.Choice(['auto', 'manual']), default='auto',
              help='验证模式：auto 自动验证，manual 手动验证')
@click.option('--output-dir', '-o', type=click.Path(), help='输出目录')
def create(prompt: str, validation_mode: str, output_dir: Optional[str]):
    """创建一个新的智能体

    示例:
        agentforge create -p "创建一个 Redis 智能体，能存储和获取键值数据"
        agentforge create -p "做一个 PostgreSQL 智能体，能管理用户数据" --validation-mode manual
    """
    click.echo(f"\n{'='*60}")
    click.echo(f"  AgentForge - 智能体自动化部署")
    click.echo(f"{'='*60}\n")
    click.echo(f"需求: {prompt}\n")
    click.echo(f"验证模式: {validation_mode}\n")
    click.echo(f"{'='*60}\n")

    try:
        Config.validate()
    except ValueError as e:
        click.secho(f"配置错误: {e}", fg="red")
        click.echo("\n请检查 .env 文件中的环境变量配置。")
        sys.exit(1)

    # 运行工作流
    engine = WorkflowEngine(validation_mode=validation_mode)
    context = asyncio.run(engine.run(prompt))

    # 显示结果
    click.echo(f"\n{'='*60}")
    click.echo(f"  执行结果")
    click.echo(f"{'='*60}\n")

    if context.error_message:
        click.secho(f"状态: 失败", fg="red")
        click.echo(f"错误: {context.error_message}\n")
    elif "intent_analysis" in context.stages_completed:
        click.secho(f"状态: 成功", fg="green")
        click.echo(f"工作流 ID: {context.workflow_id}")
        click.echo(f"完成的阶段: {', '.join(context.stages_completed)}\n")

        # 显示输出目录
        if context.resource_build:
            import json
            build_data = json.loads(context.resource_build) if isinstance(context.resource_build, str) else context.resource_build
            if "output_dir" in build_data:
                click.echo(f"输出目录: {build_data['output_dir']}")
    else:
        click.secho(f"状态: 已拒绝", fg="yellow")
        if context.intent_analysis:
            import json
            intent_data = json.loads(context.intent_analysis) if isinstance(context.intent_analysis, str) else context.intent_analysis
            if intent_data.get("rejection_reason"):
                click.echo(f"原因: {intent_data['rejection_reason']}")

    click.echo(f"\n日志文件: {Config.LOGS_DIR / (context.workflow_id + '.log')}")
    click.echo(f"{'='*60}\n")


@cli.command()
def list():
    """列出所有资源

    示例:
        agentforge list
    """
    click.echo(f"\n{'='*60}")
    click.echo(f"  AgentForge 资源库")
    click.echo(f"{'='*60}\n")

    # 列出信源
    click.secho("信源 (Sources)", fg="blue", bold=True)
    source_db = DatabaseFactory.get_source_database()
    sources = source_db.list_all()

    if sources:
        for s in sources:
            click.echo(f"  • {s.name} ({s.type.value})")
            click.echo(f"    镜像: {s.config.docker_image}")
            click.echo(f"    成功次数: {s.success_count}")
            click.echo(f"    标签: {', '.join(s.tags)}")
    else:
        click.echo("  (空)")

    click.echo()

    # 列出智能体
    click.secho("智能体 (Agents)", fg="blue", bold=True)
    agent_db = DatabaseFactory.get_agent_database()
    agents = agent_db.list_all()

    if agents:
        for a in agents:
            click.echo(f"  • {a.name} ({a.framework.value})")
            click.echo(f"    镜像: {a.config.docker_image}")
            click.echo(f"    成功次数: {a.success_count}")
            click.echo(f"    状态: {a.status.value}")
    else:
        click.echo("  (空)")

    click.echo()

    # 列出管理工具
    click.secho("管理工具 (Admin Tools)", fg="blue", bold=True)
    admin_tool_db = DatabaseFactory.get_admin_tool_database()
    tools = admin_tool_db.list_all()

    if tools:
        for t in tools:
            click.echo(f"  • {t.name} ({t.type.value})")
            if t.access_url:
                click.echo(f"    访问地址: {t.access_url}")
            click.echo(f"    成功次数: {t.success_count}")
    else:
        click.echo("  (空)")

    click.echo()

    # 列出智能体工具
    click.secho("智能体工具 (Agent Tools)", fg="blue", bold=True)
    agent_tool_db = DatabaseFactory.get_agent_tool_database()
    tools = agent_tool_db.list_all()

    if tools:
        for t in tools:
            click.echo(f"  • {t.name} ({t.tool_type})")
            if t.source_code_path:
                click.echo(f"    源码路径: {t.source_code_path}")
            click.echo(f"    成功次数: {t.success_count}")
    else:
        click.echo("  (空)")

    click.echo(f"{'='*60}\n")


@cli.command()
@click.option('--type', 'resource_type',
              type=click.Choice(['all', 'sources', 'agents', 'admin_tools', 'agent_tools']),
              default='all', help='要清除的资源类型')
@click.option('--yes', '-y', is_flag=True, help='跳过确认')
def purge(resource_type: str, yes: bool):
    """清除资源库中的所有配置

    示例:
        agentforge purge --type sources
        agentforge purge --all -y
    """
    if not yes:
        click.confirm(f'确定要清除 {resource_type} 类型的所有资源吗？', abort=True)

    click.echo(f"\n正在清除 {resource_type} 资源...\n")

    db_factory = DatabaseFactory()

    if resource_type == "all":
        counts = db_factory.purge_all()
        click.echo(f"已清除:")
        click.echo(f"  • 信源: {counts['sources']} 条")
        click.echo(f"  • 智能体: {counts['agents']} 条")
        click.echo(f"  • 管理工具: {counts['admin_tools']} 条")
        click.echo(f"  • 智能体工具: {counts['agent_tools']} 条")
    elif resource_type == "sources":
        count = db_factory.get_source_database().purge()
        click.echo(f"已清除 {count} 条信源记录")
    elif resource_type == "agents":
        count = db_factory.get_agent_database().purge()
        click.echo(f"已清除 {count} 条智能体记录")
    elif resource_type == "admin_tools":
        count = db_factory.get_admin_tool_database().purge()
        click.echo(f"已清除 {count} 条管理工具记录")
    elif resource_type == "agent_tools":
        count = db_factory.get_agent_tool_database().purge()
        click.echo(f"已清除 {count} 条智能体工具记录")

    click.echo()


@cli.command()
@click.option('--limit', '-n', default=10, help='显示最近的工作流数量')
def logs(limit: int):
    """查看工作流日志

    示例:
        agentforge logs
        agentforge logs -n 5
        agentforge logs --workflow-id <id>
    """
    workflows = LogQuery.list_workflows()[:limit]

    click.echo(f"\n{'='*60}")
    click.echo(f"  最近的工作流 (最多 {limit} 条)")
    click.echo(f"{'='*60}\n")

    if not workflows:
        click.echo("(暂无工作流记录)\n")
        return

    for wf in workflows:
        status_color = "green" if wf["status"] == "completed" else "yellow"
        click.secho(f"• {wf['workflow_id']}", fg=status_color, nl=False)
        click.echo(f" - {wf['timestamp']}")

    click.echo(f"\n使用 'agentforge show <workflow-id>' 查看详情\n")
    click.echo(f"{'='*60}\n")


@cli.command()
@click.argument('workflow_id')
def show(workflow_id: str):
    """显示工作流详情

    示例:
        agentforge show wf_20240126_123456_abc123
    """
    summary = LogQuery.get_workflow_summary(workflow_id)

    if not summary:
        click.secho(f"工作流 {workflow_id} 不存在", fg="red")
        return

    click.echo(f"\n{'='*60}")
    click.echo(f"  工作流详情: {workflow_id}")
    click.echo(f"{'='*60}\n")

    click.echo(f"状态: {summary['status']}")
    click.echo(f"开始时间: {summary['started_at']}")
    if summary.get('completed_at'):
        click.echo(f"完成时间: {summary['completed_at']}")
    click.echo(f"用户输入: {summary['user_input']}\n")

    click.secho("阶段:", bold=True)
    for stage in summary['stages']:
        status_color = "green" if stage['status'] == "success" else "red"
        click.echo(f"  • {stage['name']}: ", nl=False)
        click.secho(stage['status'], fg=status_color, nl=False)
        click.echo(f" (LLM: {stage['llm_calls']}, 工具: {stage['tool_calls']})")

    click.echo(f"\n日志文件: {Config.LOGS_DIR / workflow_id}.log")
    click.echo(f"{'='*60}\n")


@cli.command()
def status():
    """显示 AgentForge 状态"""
    click.echo(f"\n{'='*60}")
    click.echo(f"  AgentForge 状态")
    click.echo(f"{'='*60}\n")

    # 配置信息
    click.secho("配置", bold=True)
    click.echo(f"  API: {Config.ANTHROPIC_BASE_URL}")
    click.echo(f"  模型: {Config.AGENTFORGE_MODEL}")
    click.echo(f"  数据目录: {Config.DATA_DIR}")
    click.echo()

    # 数据库统计
    click.secho("资源库", bold=True)
    source_db = DatabaseFactory.get_source_database()
    agent_db = DatabaseFactory.get_agent_database()
    admin_tool_db = DatabaseFactory.get_admin_tool_database()
    agent_tool_db = DatabaseFactory.get_agent_tool_database()

    click.echo(f"  信源: {len(source_db.list_all())} 条")
    click.echo(f"  智能体: {len(agent_db.list_all())} 条")
    click.echo(f"  管理工具: {len(admin_tool_db.list_all())} 条")
    click.echo(f"  智能体工具: {len(agent_tool_db.list_all())} 条")
    click.echo()

    # 最近工作流
    click.secho("最近工作流", bold=True)
    workflows = LogQuery.list_workflows()[:3]
    if workflows:
        for wf in workflows:
            status_color = "green" if wf["status"] == "completed" else "yellow"
            click.echo(f"  • ", nl=False)
            click.secho(wf['workflow_id'][:20], fg=status_color, nl=False)
            click.echo(f"... - {wf['timestamp']}")
    else:
        click.echo("  (暂无记录)")

    click.echo()
    click.echo(f"{'='*60}\n")


@cli.command()
@click.option('--port', '-p', default=8500, help='服务器端口')
def serve(port: int):
    """启动 AgentForge Web 服务器（待实现）"""
    click.secho("Web 服务器功能尚未实现", fg="yellow")
    click.echo("请使用 CLI 命令:")
    click.echo("  agentforge create -p 'your prompt' - 创建智能体")
    click.echo("  agentforge list - 列出资源")
    click.echo("  agentforge logs - 查看日志")


def main():
    """主入口"""
    cli()


if __name__ == '__main__':
    main()
