"""
CLI主入口 - 命令行界面入口点
"""
import click
import sys
import os
from pathlib import Path

# 添加项目根目录到Python路径
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from src.config.settings import init_config, get_config
from src.cli.commands import monitor_group, report_group, config_group


@click.group()
@click.version_option(version='1.0.0', prog_name='claude-monitor')
@click.option('--config', '-c', type=click.Path(exists=True), help='配置文件路径')
@click.pass_context
def cli(ctx, config):
    """ClaudeCode API Token监控工具

    监控和分析通过智谱AI API的ClaudeCode使用情况。

    使用示例:
        \b
        # 启动监控
        claude-monitor start

        # 查看今日报告
        claude-monitor report --period today

        # 查看配置
        claude-monitor config show
    """
    # 初始化配置
    init_config(config)

    # 确保上下文对象存在
    ctx.ensure_object(dict)
    ctx.obj['config'] = get_config()


# 添加子命令组
cli.add_command(monitor_group, name='monitor')
cli.add_command(report_group, name='report')
cli.add_command(config_group, name='config')


@cli.command()
def status():
    """显示监控状态"""
    from src.monitor.database import APICallDatabase
    from src.monitor.alerts import AlertManager

    # 检查数据库
    try:
        db = APICallDatabase()
        today_usage = db.get_usage_summary('today')

        click.echo("📊 监控状态:")
        click.echo(f"  今日调用: {today_usage['total_calls']} 次")
        click.echo(f"  Token使用: {today_usage['total_tokens']:,}")
        click.echo(f"  费用: ¥{today_usage['total_cost']:.2f}")
        click.echo(f"  成功率: {today_usage['success_rate']:.1f}%")

        # 检查告警
        alert_manager = AlertManager(db)
        alerts = alert_manager.get_recent_alerts(5)
        if alerts:
            click.echo("\n⚠️ 最近告警:")
            for alert in alerts:
                click.echo(f"  {alert}")

        db.close()
    except Exception as e:
        click.echo(f"❌ 无法获取监控状态: {e}")


@cli.command()
@click.option('--days', '-d', default=7, help='显示天数')
def dashboard(days):
    """显示使用情况仪表板"""
    from src.monitor.database import APICallDatabase
    from src.monitor.analyzer import UsageAnalyzer
    from rich.console import Console
    from rich.table import Table
    from rich.panel import Panel
    from rich.layout import Layout

    try:
        # 尝试导入rich，如果没有则使用简单输出
        from rich.console import Console
        console = Console()
        use_rich = True
    except ImportError:
        use_rich = False
        console = None

    # 获取数据
    try:
        db = APICallDatabase()
        analyzer = UsageAnalyzer(db)

        # 获取统计数据
        today_usage = db.get_usage_summary('today')
        week_usage = db.get_usage_summary('week')
        model_stats = analyzer.get_model_usage()

        if use_rich and console:
            # 使用rich显示
            layout = Layout()

            # 标题
            layout.split_column(
                Layout(Panel("ClaudeCode API监控仪表板", style="bold blue"),
                       name="header", size=3),
                Layout(name="body")
            )

            layout["body"].split_row(
                Layout(name="left"),
                Layout(name="right")
            )

            # 左侧：今日统计
            today_table = Table(title="今日使用")
            today_table.add_column("指标", style="cyan")
            today_table.add_column("数值", style="green")
            today_table.add_row("调用次数", str(today_usage['total_calls']))
            today_table.add_row("Token使用", f"{today_usage['total_tokens']:,}")
            today_table.add_row("费用", f"¥{today_usage['total_cost']:.2f}")
            today_table.add_row("成功率", f"{today_usage['success_rate']:.1f}%")

            # 右侧：本周统计
            week_table = Table(title="本周使用")
            week_table.add_column("指标", style="cyan")
            week_table.add_column("数值", style="green")
            week_table.add_row("调用次数", str(week_usage['total_calls']))
            week_table.add_row("Token使用", f"{week_usage['total_tokens']:,}")
            week_table.add_row("费用", f"¥{week_usage['total_cost']:.2f}")
            week_table.add_row("成功率", f"{week_usage['success_rate']:.1f}%")

            layout["left"].update(Panel(today_table))
            layout["right"].update(Panel(week_table))

            console.print(layout)
        else:
            # 简单文本输出
            print("\n📊 ClaudeCode API监控仪表板")
            print("=" * 50)

            print("\n📅 今日使用:")
            print(f"  调用次数: {today_usage['total_calls']}")
            print(f"  Token使用: {today_usage['total_tokens']:,}")
            print(f"  费用: ¥{today_usage['total_cost']:.2f}")
            print(f"  成功率: {today_usage['success_rate']:.1f}%")

            print("\n📈 本周使用:")
            print(f"  调用次数: {week_usage['total_calls']}")
            print(f"  Token使用: {week_usage['total_tokens']:,}")
            print(f"  费用: ¥{week_usage['total_cost']:.2f}")
            print(f"  成功率: {week_usage['success_rate']:.1f}%")

        if not model_usage.empty:
            if use_rich and console:
                model_table = Table(title="模型使用排行")
                model_table.add_column("模型", style="cyan")
                model_table.add_column("调用次数", justify="right")
                model_table.add_column("费用", justify="right")
                model_table.add_column("占比", justify="right")

                total_cost = model_usage['cost'].sum()
                for _, row in model_usage.head(5).iterrows():
                    percentage = (row['cost'] / total_cost * 100) if total_cost > 0 else 0
                    model_table.add_row(
                        row['model'],
                        str(row['calls']),
                        f"¥{row['cost']:.2f}",
                        f"{percentage:.1f}%"
                    )

                console.print(model_table)
            else:
                print("\n🤖 模型使用排行:")
                total_cost = model_usage['cost'].sum()
                for _, row in model_usage.head(5).iterrows():
                    percentage = (row['cost'] / total_cost * 100) if total_cost > 0 else 0
                    print(f"  {row['model']}: {row['calls']}次, ¥{row['cost']:.2f} ({percentage:.1f}%)")

        db.close()

    except Exception as e:
        click.echo(f"❌ 无法生成仪表板: {e}")


@cli.command()
def init():
    """初始化监控系统"""
    from src.config.settings import Config
    import shutil

    # 创建配置目录
    config_dir = Path.home() / '.claude-monitor'
    config_dir.mkdir(exist_ok=True)

    # 创建默认配置文件
    default_config = config_dir / 'config.yaml'
    if not default_config.exists():
        # 复制示例配置
        source_config = Path(__file__).parent.parent.parent / 'config' / 'monitor.yaml'
        if source_config.exists():
            shutil.copy(source_config, default_config)
            click.echo(f"✅ 配置文件已创建: {default_config}")
        else:
            # 创建基本配置
            config = Config()
            config.save()
            click.echo(f"✅ 默认配置文件已创建: {default_config}")
    else:
        click.echo(f"⚠️  配置文件已存在: {default_config}")

    # 创建数据目录
    data_dir = config_dir / 'data'
    data_dir.mkdir(exist_ok=True)
    click.echo(f"✅ 数据目录已准备: {data_dir}")

    # 创建日志目录
    log_dir = config_dir / 'logs'
    log_dir.mkdir(exist_ok=True)
    click.echo(f"✅ 日志目录已准备: {log_dir}")

    click.echo("\n🎉 初始化完成！")
    click.echo("\n下一步:")
    click.echo("1. 运行 'claude-monitor start' 启动监控")
    click.echo("2. 设置环境变量:")
    click.echo(f"   export HTTP_PROXY=http://localhost:{get_config().get_proxy_port()}")
    click.echo(f"   export HTTPS_PROXY=http://localhost:{get_config().get_proxy_port()}")


if __name__ == '__main__':
    cli()