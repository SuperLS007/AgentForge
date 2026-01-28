"""
AgentForge CLI
美化的交互式命令行界面
"""

import asyncio
import sys
from pathlib import Path
from typing import Optional, List, Tuple

from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.prompt import Prompt, Confirm
from rich.text import Text
from rich import box
from rich.layout import Layout
from rich.align import Align

from agentforge import Config
from agentforge.workflow.engine import WorkflowEngine
from agentforge.database.database import DatabaseFactory
from agentforge.database.models import Source, Agent, AdminTool


console = Console()


# ============================
# 装饰面板和标题
# ============================

def show_banner():
    """显示程序横幅"""
    banner = Text()
    # ASCII 艺术字: AGENTFORGE
    banner.append("\n █████╗  ██████╗ ███████╗███╗   ██╗████████╗███████╗ ██████╗ ██████╗  ██████╗ ███████╗\n", style="bold cyan")
    banner.append("██╔══██╗██╔════╝ ██╔════╝████╗  ██║╚══██╔══╝██╔════╝██╔═══██╗██╔══██╗██╔════╝ ██╔════╝\n", style="bold cyan")
    banner.append("███████║██║  ███╗█████╗  ██╔██╗ ██║   ██║   █████╗  ██║   ██║██████╔╝██║  ███╗█████╗\n", style="bold cyan")
    banner.append("██╔══██║██║   ██║██╔══╝  ██║╚██╗██║   ██║   ██╔══╝  ██║   ██║██╔══██╗██║   ██║██╔══╝\n", style="bold cyan")
    banner.append("██║  ██║╚██████╔╝███████╗██║ ╚████║   ██║   ██║     ╚██████╔╝██║  ██║╚██████╔╝███████╗\n", style="bold cyan")
    banner.append("╚═╝  ╚═╝ ╚═════╝ ╚══════╝╚═╝  ╚═══╝   ╚═╝   ╚═╝      ╚═════╝ ╚═╝  ╚═╝ ╚═════╝ ╚══════╝\n", style="bold cyan")
    banner.append("\n           智能体自动化部署框架 v", style="white")
    banner.append(f"{__version__}\n", style="bold green")

    panel = Panel(
        Align.center(banner),
        border_style="cyan",
        box=box.DOUBLE,
        padding=(0, 2)
    )
    console.print(panel)


def show_header(title: str):
    """显示功能标题"""
    header = Text(title, style="bold yellow")
    console.print(Panel(header, border_style="yellow", box=box.ROUNDED))


def show_success(message: str):
    """显示成功消息"""
    console.print(f"[bold green]✓[/bold green] {message}")


def show_error(message: str):
    """显示错误消息"""
    console.print(f"[bold red]✗[/bold red] {message}")


def show_info(message: str):
    """显示信息消息"""
    console.print(f"[bold cyan]ℹ[/bold cyan] {message}")


def show_warning(message: str):
    """显示警告消息"""
    console.print(f"[bold yellow]⚠[/bold yellow] {message}")


# ============================
# 主菜单
# ============================

def main_menu():
    """主菜单"""
    menu_options = [
        ("1", "[green]create[/green]", "创建新的智能体"),
        ("2", "[blue]list[/blue]", "查看资源数据库"),
        ("3", "[red]purge[/red]", "清除资源库"),
        ("0", "[dim]exit[/dim]", "退出程序"),
    ]

    while True:
        console.clear()
        show_banner()

        table = Table(show_header=False, box=box.ROUNDED, border_style="cyan")
        table.add_column("选项", style="bold cyan", width=8)
        table.add_column("命令", style="bold white", width=15)
        table.add_column("说明", style="dim white")

        for key, cmd, desc in menu_options:
            table.add_row(key, cmd, desc)

        console.print(table)
        console.print()

        choice = Prompt.ask(
            "[bold yellow]请选择操作[/bold yellow]",
            choices=["0", "1", "2", "3", "create", "list", "purge", "exit"],
            default="exit"
        ).lower()

        if choice in ["0", "exit"]:
            console.print("\n[bold cyan]再见！[/bold cyan]\n")
            sys.exit(0)
        elif choice in ["1", "create"]:
            create_menu()
        elif choice in ["2", "list"]:
            list_menu()
        elif choice in ["3", "purge"]:
            purge_menu()


# ============================
# Create 菜单
# ============================

def create_menu():
    """创建智能体菜单"""
    console.clear()
    show_banner()
    show_header("创建智能体")

    console.print("\n[dim]请用自然语言描述您想要创建的智能体需求...[/dim]\n")

    try:
        Config.validate()
    except ValueError as e:
        show_error(f"配置错误: {e}")
        console.print("\n[yellow]请检查 .env 文件中的环境变量配置。[/yellow]")
        Prompt.ask("\n[bold cyan]按 Enter 返回主菜单[/bold cyan]")
        return

    prompt = Prompt.ask("[bold green]请输入需求描述[/bold green]", console=console)

    if not prompt.strip():
        show_warning("输入不能为空")
        Prompt.ask("\n[bold cyan]按 Enter 返回[/bold cyan]")
        return

    # 选择验证模式
    console.print("\n[bold cyan]验证模式：[/bold cyan]")
    console.print("  [green]1. auto[/green]    - 自动验证（推荐）")
    console.print("  [yellow]2. manual[/yellow] - 手动验证")

    validation_choice = Prompt.ask(
        "\n[bold yellow]请选择验证模式[/bold yellow]",
        choices=["1", "2", "auto", "manual"],
        default="auto"
    ).lower()

    validation_mode = "auto" if validation_choice in ["1", "auto"] else "manual"

    # 运行工作流
    console.print("\n[bold cyan]正在创建智能体...[/bold cyan]\n")

    with console.status("[bold yellow]正在处理中...[/bold yellow]") as status:
        engine = WorkflowEngine(validation_mode=validation_mode)
        context = asyncio.run(engine.run(prompt))

    # 显示结果
    console.clear()
    show_banner()
    show_header("执行结果")

    if context.error_message:
        show_error("创建失败")
        console.print(f"\n[red]错误: {context.error_message}[/red]\n")
    elif "intent_analysis" in context.stages_completed:
        show_success("创建成功")
        console.print(f"\n[bold]工作流 ID:[/bold] {context.workflow_id}")
        console.print(f"[bold]完成的阶段:[/bold] {', '.join(context.stages_completed)}\n")

        # 显示输出目录
        if context.resource_build:
            import json
            build_data = json.loads(context.resource_build) if isinstance(context.resource_build, str) else context.resource_build
            if "output_dir" in build_data:
                console.print(f"[bold]输出目录:[/bold] {build_data['output_dir']}")
    else:
        show_warning("已拒绝")
        if context.intent_analysis:
            import json
            intent_data = json.loads(context.intent_analysis) if isinstance(context.intent_analysis, str) else context.intent_analysis
            if intent_data.get("rejection_reason"):
                console.print(f"\n[yellow]原因: {intent_data['rejection_reason']}[/yellow]")

    console.print(f"\n[dim]日志文件: {Config.LOGS_DIR / (context.workflow_id + '.log')}[/dim]\n")

    Prompt.ask("[bold cyan]按 Enter 返回主菜单[/bold cyan]")


# ============================
# List 菜单
# ============================

def list_menu():
    """列出资源菜单"""
    while True:
        console.clear()
        show_banner()
        show_header("资源数据库")

        # 获取各类型资源数量
        source_db = DatabaseFactory.get_source_database()
        agent_db = DatabaseFactory.get_agent_database()
        admin_tool_db = DatabaseFactory.get_admin_tool_database()

        source_count = len(source_db.list_all())
        agent_count = len(agent_db.list_all())
        admin_tool_count = len(admin_tool_db.list_all())
        total = source_count + agent_count + admin_tool_count

        # 显示汇总信息
        console.print("\n[bold]资源统计汇总：[/bold]\n")
        console.print(f"  📦 信源:       [cyan]{source_count}[/cyan] 条")
        console.print(f"  🤖 智能体:     [cyan]{agent_count}[/cyan] 条")
        console.print(f"  🔧 管理工具:   [cyan]{admin_tool_count}[/cyan] 条")
        console.print(f"  [bold]总计:       [yellow]{total}[/yellow] 条\n")

        # 如果数据库为空，直接返回
        if total == 0:
            console.print("[dim]资源库为空，请先创建智能体以积累资源。[/dim]\n")
            Prompt.ask("[bold cyan]按 Enter 返回主菜单[/bold cyan]")
            return

        # 操作选项
        table = Table(show_header=False, box=box.ROUNDED, border_style="cyan")
        table.add_column("选项", style="bold cyan", width=8)
        table.add_column("操作", style="bold white")

        table.add_row("1", "查看 📦 信源详情")
        table.add_row("2", "查看 🤖 智能体详情")
        table.add_row("3", "查看 🔧 管理工具详情")
        table.add_row("4", "查看全部资源（列表视图）")
        table.add_row("0", "← 返回主菜单")

        console.print(table)
        console.print()

        choice = Prompt.ask(
            "[bold yellow]请选择要查看的资源类型[/bold yellow]",
            choices=["0", "1", "2", "3", "4"],
            default="0"
        )

        if choice == "0":
            return
        elif choice == "1":
            list_sources_menu(source_db)
        elif choice == "2":
            list_agents_menu(agent_db)
        elif choice == "3":
            list_admin_tools_menu(admin_tool_db)
        elif choice == "4":
            list_all_view_menu()


def list_sources_menu(source_db):
    """查看信源详情菜单"""
    while True:
        console.clear()
        show_banner()
        show_header("📦 信源资源库")

        sources = source_db.list_all()

        if not sources:
            console.print("\n[dim]信源库为空[/dim]\n")
            Prompt.ask("[bold cyan]按 Enter 返回[/bold cyan]")
            return

        # 显示信源列表
        table = Table(box=box.ROUNDED, border_style="cyan")
        table.add_column("序号", style="bold cyan", width=6)
        table.add_column("名称", style="bold green")
        table.add_column("类型", style="yellow")
        table.add_column("Docker 镜像", style="dim white")
        table.add_column("端口", style="blue")
        table.add_column("成功", style="green", justify="right")
        table.add_column("修复", style="magenta", justify="right")

        for i, s in enumerate(sources, 1):
            fix_count = len(s.fixes_applied)
            table.add_row(
                str(i),
                s.name,
                s.type.value,
                s.config.docker_image[:30] + "..." if len(s.config.docker_image) > 30 else s.config.docker_image,
                str(s.config.port),
                str(s.success_count),
                str(fix_count)
            )

        console.print(table)
        console.print()

        # 操作选项
        console.print("[bold yellow]操作选项：[/bold yellow]")
        console.print("  [cyan]1-n[/cyan]     - 查看指定序号信源的详细配置")
        console.print("  [dim]0[/dim]       - 返回上一级")
        console.print()

        choice = Prompt.ask("[bold yellow]请选择[/bold yellow]", default="0")

        if choice == "0":
            return
        else:
            try:
                idx = int(choice) - 1
                if 0 <= idx < len(sources):
                    show_source_detail(sources[idx])
                    Prompt.ask("\n按 Enter 继续")
                else:
                    show_warning("序号超出范围")
                    Prompt.ask("\n按 Enter 继续")
            except ValueError:
                show_warning("无效的输入")
                Prompt.ask("\n按 Enter 继续")


def show_source_detail(source):
    """显示信源详细信息"""
    console.clear()
    show_banner()
    show_header(f"📦 {source.name} - 详细信息")

    # 基本信息
    info_table = Table(box=box.ROUNDED, border_style="cyan", show_header=False)
    info_table.add_column("属性", style="bold yellow")
    info_table.add_column("值", style="white")

    info_table.add_row("ID", source.id[:8] + "...")
    info_table.add_row("名称", source.name)
    info_table.add_row("类型", source.type.value)
    info_table.add_row("描述", source.description or "-")
    info_table.add_row("Docker 镜像", source.config.docker_image)
    info_table.add_row("版本", source.config.version)
    info_table.add_row("端口", str(source.config.port))
    info_table.add_row("成功次数", str(source.success_count))
    info_table.add_row("修复记录", str(len(source.fixes_applied)) + " 条")

    console.print(info_table)
    console.print()

    # 环境变量
    if source.config.environment:
        console.print("[bold]环境变量：[/bold]")
        env_table = Table(box=box.ROUNDED, border_style="dim")
        env_table.add_column("变量名", style="cyan")
        env_table.add_column("值", style="white")
        for key, value in source.config.environment.items():
            env_table.add_row(key, str(value)[:50])
        console.print(env_table)
        console.print()

    # 修复记录
    if source.fixes_applied:
        console.print("[bold]修复记录：[/bold]")
        fix_table = Table(box=box.ROUNDED, border_style="magenta")
        fix_table.add_column("序号", style="bold magenta", width=6)
        fix_table.add_column("问题描述", style="white")
        fix_table.add_column("解决方案", style="green")
        for i, fix in enumerate(source.fixes_applied[:5], 1):  # 最多显示5条
            fix_table.add_row(str(i), fix.issue[:50], fix.solution[:50])
        console.print(fix_table)
        if len(source.fixes_applied) > 5:
            console.print(f"[dim]...还有 {len(source.fixes_applied) - 5} 条记录[/dim]")
        console.print()

    # 标签
    if source.tags:
        console.print(f"[bold]标签：[/bold] {', '.join(source.tags)}")
        console.print()


def list_agents_menu(agent_db):
    """查看智能体详情菜单"""
    while True:
        console.clear()
        show_banner()
        show_header("🤖 智能体资源库")

        agents = agent_db.list_all()

        if not agents:
            console.print("\n[dim]智能体库为空[/dim]\n")
            Prompt.ask("[bold cyan]按 Enter 返回[/bold cyan]")
            return

        # 显示智能体列表
        table = Table(box=box.ROUNDED, border_style="cyan")
        table.add_column("序号", style="bold cyan", width=6)
        table.add_column("名称", style="bold green")
        table.add_column("框架", style="yellow")
        table.add_column("状态", style="blue")
        table.add_column("端口", style="dim white")
        table.add_column("成功", style="green", justify="right")
        table.add_column("修复", style="magenta", justify="right")

        for i, a in enumerate(agents, 1):
            fix_count = len(a.fixes_applied)
            table.add_row(
                str(i),
                a.name,
                a.framework.value,
                a.status.value,
                str(a.config.server_port),
                str(a.success_count),
                str(fix_count)
            )

        console.print(table)
        console.print()

        # 操作选项
        console.print("[bold yellow]操作选项：[/bold yellow]")
        console.print("  [cyan]1-n[/cyan]     - 查看指定序号智能体的详细配置")
        console.print("  [dim]0[/dim]       - 返回上一级")
        console.print()

        choice = Prompt.ask("[bold yellow]请选择[/bold yellow]", default="0")

        if choice == "0":
            return
        else:
            try:
                idx = int(choice) - 1
                if 0 <= idx < len(agents):
                    show_agent_detail(agents[idx])
                    Prompt.ask("\n按 Enter 继续")
                else:
                    show_warning("序号超出范围")
                    Prompt.ask("\n按 Enter 继续")
            except ValueError:
                show_warning("无效的输入")
                Prompt.ask("\n按 Enter 继续")


def show_agent_detail(agent):
    """显示智能体详细信息"""
    console.clear()
    show_banner()
    show_header(f"🤖 {agent.name} - 详细信息")

    # 基本信息
    info_table = Table(box=box.ROUNDED, border_style="cyan", show_header=False)
    info_table.add_column("属性", style="bold yellow")
    info_table.add_column("值", style="white")

    info_table.add_row("ID", agent.id[:8] + "...")
    info_table.add_row("名称", agent.name)
    info_table.add_row("框架", agent.framework.value)
    info_table.add_row("状态", agent.status.value)
    info_table.add_row("描述", agent.description or "-")
    info_table.add_row("Docker 镜像", agent.config.docker_image)
    info_table.add_row("服务端口", str(agent.config.server_port))
    info_table.add_row("成功次数", str(agent.success_count))
    info_table.add_row("修复记录", str(len(agent.fixes_applied)) + " 条")

    console.print(info_table)
    console.print()

    # 系统提示词
    if agent.system_prompt:
        console.print("[bold]系统提示词：[/bold]")
        console.print(f"[dim]{agent.system_prompt[:200]}...[/dim]\n")

    # 依赖
    if agent.config.dependencies:
        console.print(f"[bold]依赖库：[/bold] {', '.join(agent.config.dependencies)}\n")

    # 修复记录
    if agent.fixes_applied:
        console.print("[bold]修复记录：[/bold]")
        fix_table = Table(box=box.ROUNDED, border_style="magenta")
        fix_table.add_column("序号", style="bold magenta", width=6)
        fix_table.add_column("问题描述", style="white")
        fix_table.add_column("解决方案", style="green")
        for i, fix in enumerate(agent.fixes_applied[:5], 1):
            fix_table.add_row(str(i), fix.issue[:50], fix.solution[:50])
        console.print(fix_table)
        if len(agent.fixes_applied) > 5:
            console.print(f"[dim]...还有 {len(agent.fixes_applied) - 5} 条记录[/dim]")
        console.print()


def list_admin_tools_menu(admin_tool_db):
    """查看管理工具详情菜单"""
    while True:
        console.clear()
        show_banner()
        show_header("🔧 管理工具资源库")

        tools = admin_tool_db.list_all()

        if not tools:
            console.print("\n[dim]管理工具库为空[/dim]\n")
            Prompt.ask("[bold cyan]按 Enter 返回[/bold cyan]")
            return

        # 显示管理工具列表
        table = Table(box=box.ROUNDED, border_style="cyan")
        table.add_column("序号", style="bold cyan", width=6)
        table.add_column("名称", style="bold green")
        table.add_column("类型", style="yellow")
        table.add_column("访问地址", style="blue")
        table.add_column("成功", style="green", justify="right")

        for i, t in enumerate(tools, 1):
            access_url = t.access_url or "-"
            table.add_row(
                str(i),
                t.name,
                t.type.value,
                access_url[:40] if access_url != "-" else "-",
                str(t.success_count)
            )

        console.print(table)
        console.print()

        # 操作选项
        console.print("[bold yellow]操作选项：[/bold yellow]")
        console.print("  [cyan]1-n[/cyan]     - 查看指定序号管理工具的详细配置")
        console.print("  [dim]0[/dim]       - 返回上一级")
        console.print()

        choice = Prompt.ask("[bold yellow]请选择[/bold yellow]", default="0")

        if choice == "0":
            return
        else:
            try:
                idx = int(choice) - 1
                if 0 <= idx < len(tools):
                    show_admin_tool_detail(tools[idx])
                    Prompt.ask("\n按 Enter 继续")
                else:
                    show_warning("序号超出范围")
                    Prompt.ask("\n按 Enter 继续")
            except ValueError:
                show_warning("无效的输入")
                Prompt.ask("\n按 Enter 继续")


def show_admin_tool_detail(tool):
    """显示管理工具详细信息"""
    console.clear()
    show_banner()
    show_header(f"🔧 {tool.name} - 详细信息")

    # 基本信息
    info_table = Table(box=box.ROUNDED, border_style="cyan", show_header=False)
    info_table.add_column("属性", style="bold yellow")
    info_table.add_column("值", style="white")

    info_table.add_row("ID", tool.id[:8] + "...")
    info_table.add_row("名称", tool.name)
    info_table.add_row("类型", tool.type.value)
    info_table.add_row("描述", tool.description or "-")
    info_table.add_row("访问地址", tool.access_url or "-")
    info_table.add_row("成功次数", str(tool.success_count))

    console.print(info_table)
    console.print()

    # 配置信息
    if tool.config:
        console.print("[bold]配置信息：[/bold]")
        config_table = Table(box=box.ROUNDED, border_style="dim")
        config_table.add_column("键", style="cyan")
        config_table.add_column("值", style="white")
        for key, value in tool.config.items():
            config_table.add_row(str(key), str(value))
        console.print(config_table)
        console.print()


def list_all_view_menu():
    """显示全部资源（列表视图）"""
    console.clear()
    show_banner()
    show_header("全部资源列表")

    # 创建表格
    table = Table(box=box.ROUNDED, border_style="cyan")
    table.add_column("类型", style="bold cyan", width=15)
    table.add_column("名称", style="bold green")
    table.add_column("详细信息", style="dim white")
    table.add_column("成功次数", style="yellow", justify="right")

    # 信源
    source_db = DatabaseFactory.get_source_database()
    sources = source_db.list_all()

    if sources:
        for s in sources:
            detail = f"[dim]{s.type.value} | {s.config.docker_image}[/dim]"
            table.add_row("📦 信源", s.name, detail, str(s.success_count))
    else:
        table.add_row("📦 信源", "[dim](空)[/dim]", "", "")

    # 智能体
    agent_db = DatabaseFactory.get_agent_database()
    agents = agent_db.list_all()

    if agents:
        for a in agents:
            detail = f"[dim]{a.framework.value} | {a.status.value}[/dim]"
            table.add_row("🤖 智能体", a.name, detail, str(a.success_count))
    else:
        table.add_row("🤖 智能体", "[dim](空)[/dim]", "", "")

    # 管理工具
    admin_tool_db = DatabaseFactory.get_admin_tool_database()
    admin_tools = admin_tool_db.list_all()

    if admin_tools:
        for t in admin_tools:
            detail = f"[dim]{t.type.value}[/dim]"
            table.add_row("🔧 管理工具", t.name, detail, str(t.success_count))
    else:
        table.add_row("🔧 管理工具", "[dim](空)[/dim]", "", "")

    console.print(table)
    console.print()

    # 统计信息
    total = len(sources) + len(agents) + len(admin_tools)
    console.print(f"[bold]总计:[/bold] {total} 条资源记录")
    console.print(f"  [dim]• 信源: {len(sources)}[/dim]")
    console.print(f"  [dim]• 智能体: {len(agents)}[/dim]")
    console.print(f"  [dim]• 管理工具: {len(admin_tools)}[/dim]")
    console.print()

    Prompt.ask("[bold cyan]按 Enter 返回[/bold cyan]")


# ============================
# Purge 菜单
# ============================

def purge_menu():
    """清除资源菜单（多级菜单）"""
    while True:
        console.clear()
        show_banner()
        show_header("清除资源库")

        # 显示各类型资源数量
        source_db = DatabaseFactory.get_source_database()
        agent_db = DatabaseFactory.get_agent_database()
        admin_tool_db = DatabaseFactory.get_admin_tool_database()

        source_count = len(source_db.list_all())
        agent_count = len(agent_db.list_all())
        admin_tool_count = len(admin_tool_db.list_all())

        console.print("\n[bold]当前资源统计：[/bold]\n")
        console.print(f"  📦 信源: [cyan]{source_count}[/cyan] 条")
        console.print(f"  🤖 智能体: [cyan]{agent_count}[/cyan] 条")
        console.print(f"  🔧 管理工具: [cyan]{admin_tool_count}[/cyan] 条")
        console.print()

        table = Table(show_header=False, box=box.ROUNDED, border_style="red")
        table.add_column("选项", style="bold red", width=8)
        table.add_column("操作", style="bold white")

        table.add_row("1", "清除 📦 信源")
        table.add_row("2", "清除 🤖 智能体")
        table.add_row("3", "清除 🔧 管理工具")
        table.add_row("4", "清除 [bold red]全部[/bold red]")
        table.add_row("0", "← 返回主菜单")

        console.print(table)
        console.print()

        choice = Prompt.ask(
            "[bold yellow]请选择要清除的资源类型[/bold yellow]",
            choices=["0", "1", "2", "3", "4"],
            default="0"
        )

        if choice == "0":
            return
        elif choice == "1":
            if source_count == 0:
                show_warning("信源数据库为空，无需清除")
                Prompt.ask("\n按 Enter 继续")
            else:
                purge_sources_menu(source_db)
        elif choice == "2":
            if agent_count == 0:
                show_warning("智能体数据库为空，无需清除")
                Prompt.ask("\n按 Enter 继续")
            else:
                purge_agents_menu(agent_db)
        elif choice == "3":
            if admin_tool_count == 0:
                show_warning("管理工具数据库为空，无需清除")
                Prompt.ask("\n按 Enter 继续")
            else:
                purge_admin_tools_menu(admin_tool_db)
        elif choice == "4":
            total_count = source_count + agent_count + admin_tool_count
            if total_count == 0:
                show_warning("所有数据库均为空，无需清除")
                Prompt.ask("\n按 Enter 继续")
            else:
                purge_all_menu()


def purge_sources_menu(source_db):
    """清除信源子菜单"""
    while True:
        console.clear()
        show_banner()
        show_header("清除信源")

        sources = source_db.list_all()

        if not sources:
            show_warning("信源数据库为空")
            Prompt.ask("\n按 Enter 返回")
            return

        # 显示信源列表
        table = Table(box=box.ROUNDED, border_style="cyan")
        table.add_column("序号", style="bold cyan", width=6)
        table.add_column("名称", style="bold green")
        table.add_column("类型", style="yellow")
        table.add_column("镜像", style="dim white")
        table.add_column("成功次数", justify="right")

        for i, s in enumerate(sources, 1):
            table.add_row(str(i), s.name, s.type.value, s.config.docker_image, str(s.success_count))

        console.print(table)
        console.print()

        # 操作选项
        console.print("[bold yellow]操作选项：[/bold yellow]")
        console.print("  [red]1-n[/red]     - 删除指定序号的信源")
        console.print("  [red]all[/red]     - 删除全部信源")
        console.print("  [dim]0[/dim]       - 返回上一级")
        console.print()

        choice = Prompt.ask("[bold yellow]请选择[/bold yellow]", default="0").lower()

        if choice == "0":
            return
        elif choice == "all":
            if Confirm.ask(f"\n[bold red]确定要删除全部 {len(sources)} 条信源吗？[/bold red]", default=False):
                count = source_db.purge()
                show_success(f"已清除 {count} 条信源记录")
                Prompt.ask("\n按 Enter 继续")
                return
        else:
            try:
                idx = int(choice) - 1
                if 0 <= idx < len(sources):
                    source = sources[idx]
                    if Confirm.ask(f"\n[bold red]确定要删除信源 '{source.name}' 吗？[/bold red]", default=False):
                        source_db.delete(source.id)
                        show_success(f"已删除信源 '{source.name}'")
                        Prompt.ask("\n按 Enter 继续")
                        return
                else:
                    show_warning("序号超出范围")
                    Prompt.ask("\n按 Enter 继续")
            except ValueError:
                show_warning("无效的输入")
                Prompt.ask("\n按 Enter 继续")


def purge_agents_menu(agent_db):
    """清除智能体子菜单"""
    while True:
        console.clear()
        show_banner()
        show_header("清除智能体")

        agents = agent_db.list_all()

        if not agents:
            show_warning("智能体数据库为空")
            Prompt.ask("\n按 Enter 返回")
            return

        # 显示智能体列表
        table = Table(box=box.ROUNDED, border_style="cyan")
        table.add_column("序号", style="bold cyan", width=6)
        table.add_column("名称", style="bold green")
        table.add_column("框架", style="yellow")
        table.add_column("状态", style="dim white")
        table.add_column("成功次数", justify="right")

        for i, a in enumerate(agents, 1):
            table.add_row(str(i), a.name, a.framework.value, a.status.value, str(a.success_count))

        console.print(table)
        console.print()

        # 操作选项
        console.print("[bold yellow]操作选项：[/bold yellow]")
        console.print("  [red]1-n[/red]     - 删除指定序号的智能体")
        console.print("  [red]all[/red]     - 删除全部智能体")
        console.print("  [dim]0[/dim]       - 返回上一级")
        console.print()

        choice = Prompt.ask("[bold yellow]请选择[/bold yellow]", default="0").lower()

        if choice == "0":
            return
        elif choice == "all":
            if Confirm.ask(f"\n[bold red]确定要删除全部 {len(agents)} 条智能体吗？[/bold red]", default=False):
                count = agent_db.purge()
                show_success(f"已清除 {count} 条智能体记录")
                Prompt.ask("\n按 Enter 继续")
                return
        else:
            try:
                idx = int(choice) - 1
                if 0 <= idx < len(agents):
                    agent = agents[idx]
                    if Confirm.ask(f"\n[bold red]确定要删除智能体 '{agent.name}' 吗？[/bold red]", default=False):
                        agent_db.delete(agent.id)
                        show_success(f"已删除智能体 '{agent.name}'")
                        Prompt.ask("\n按 Enter 继续")
                        return
                else:
                    show_warning("序号超出范围")
                    Prompt.ask("\n按 Enter 继续")
            except ValueError:
                show_warning("无效的输入")
                Prompt.ask("\n按 Enter 继续")


def purge_admin_tools_menu(admin_tool_db):
    """清除管理工具子菜单"""
    while True:
        console.clear()
        show_banner()
        show_header("清除管理工具")

        tools = admin_tool_db.list_all()

        if not tools:
            show_warning("管理工具数据库为空")
            Prompt.ask("\n按 Enter 返回")
            return

        # 显示管理工具列表
        table = Table(box=box.ROUNDED, border_style="cyan")
        table.add_column("序号", style="bold cyan", width=6)
        table.add_column("名称", style="bold green")
        table.add_column("类型", style="yellow")
        table.add_column("访问地址", style="dim white")
        table.add_column("成功次数", justify="right")

        for i, t in enumerate(tools, 1):
            access_url = t.access_url or "-"
            table.add_row(str(i), t.name, t.type.value, access_url, str(t.success_count))

        console.print(table)
        console.print()

        # 操作选项
        console.print("[bold yellow]操作选项：[/bold yellow]")
        console.print("  [red]1-n[/red]     - 删除指定序号的管理工具")
        console.print("  [red]all[/red]     - 删除全部管理工具")
        console.print("  [dim]0[/dim]       - 返回上一级")
        console.print()

        choice = Prompt.ask("[bold yellow]请选择[/bold yellow]", default="0").lower()

        if choice == "0":
            return
        elif choice == "all":
            if Confirm.ask(f"\n[bold red]确定要删除全部 {len(tools)} 条管理工具吗？[/bold red]", default=False):
                count = admin_tool_db.purge()
                show_success(f"已清除 {count} 条管理工具记录")
                Prompt.ask("\n按 Enter 继续")
                return
        else:
            try:
                idx = int(choice) - 1
                if 0 <= idx < len(tools):
                    tool = tools[idx]
                    if Confirm.ask(f"\n[bold red]确定要删除管理工具 '{tool.name}' 吗？[/bold red]", default=False):
                        admin_tool_db.delete(tool.id)
                        show_success(f"已删除管理工具 '{tool.name}'")
                        Prompt.ask("\n按 Enter 继续")
                        return
                else:
                    show_warning("序号超出范围")
                    Prompt.ask("\n按 Enter 继续")
            except ValueError:
                show_warning("无效的输入")
                Prompt.ask("\n按 Enter 继续")


def purge_all_menu():
    """清除全部资源"""
    console.clear()
    show_banner()
    show_header("清除全部资源")

    # 显示将要清除的统计
    source_db = DatabaseFactory.get_source_database()
    agent_db = DatabaseFactory.get_agent_database()
    admin_tool_db = DatabaseFactory.get_admin_tool_database()

    source_count = len(source_db.list_all())
    agent_count = len(agent_db.list_all())
    admin_tool_count = len(admin_tool_db.list_all())

    console.print("\n[bold red]⚠ 警告：此操作将清除以下所有资源：[/bold red]\n")
    console.print(f"  📦 信源: [cyan]{source_count}[/cyan] 条")
    console.print(f"  🤖 智能体: [cyan]{agent_count}[/cyan] 条")
    console.print(f"  🔧 管理工具: [cyan]{admin_tool_count}[/cyan] 条")
    console.print()

    if Confirm.ask("[bold red]确定要清除全部资源吗？此操作不可撤销！[/bold red]", default=False):
        counts = DatabaseFactory.purge_all()
        console.print()
        show_success("清除完成")
        console.print(f"\n  已清除信源: [cyan]{counts['sources']}[/cyan] 条")
        console.print(f"  已清除智能体: [cyan]{counts['agents']}[/cyan] 条")
        console.print(f"  已清除管理工具: [cyan]{counts['admin_tools']}[/cyan] 条")
        console.print()
    else:
        show_info("已取消操作")

    Prompt.ask("\n按 Enter 返回")


# ============================
# 主入口
# ============================

__version__ = "0.1.0"


def main():
    """主入口"""
    try:
        main_menu()
    except KeyboardInterrupt:
        console.print("\n\n[bold yellow]程序已中断[/bold yellow]\n")
        sys.exit(0)
    except Exception as e:
        console.print(f"\n[bold red]发生错误: {e}[/bold red]\n")
        sys.exit(1)


if __name__ == '__main__':
    main()
