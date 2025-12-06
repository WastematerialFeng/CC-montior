"""
CLI命令实现 - 各个子命令的具体实现
"""
import click
import os
import sys
import time
import signal
import json
from datetime import datetime
from pathlib import Path

from src.monitor.proxy import ProxyServer
from src.monitor.database import APICallDatabase
from src.monitor.analyzer import UsageAnalyzer
from src.monitor.alerts import AlertManager
from src.config.settings import get_config


# 监控命令组
@click.group()
def monitor_group():
    """监控相关命令"""
    pass


@monitor_group.command()
@click.option('--port', '-p', type=int, help='代理服务器端口')
@click.option('--daemon', '-d', is_flag=True, help='后台运行')
@click.option('--db-path', help='数据库路径')
def start(port, daemon, db_path):
    """启动API监控服务"""
    config = get_config()
    proxy_port = port or config.get_proxy_port()
    db_path = db_path or config.get_database_path()

    click.echo(f"🚀 启动API监控服务...")
    click.echo(f"   端口: {proxy_port}")
    click.echo(f"   数据库: {db_path}")

    if daemon:
        # 后台运行
        import subprocess
        import platform

        if platform.system() == 'Windows':
            # Windows后台运行
            cmd = [sys.executable] + sys.argv
            subprocess.Popen(cmd, creationflags=subprocess.CREATE_NEW_CONSOLE)
            click.echo("✅ 监控服务已在后台启动")
        else:
            # Unix-like系统后台运行
            cmd = [sys.executable, '-m', 'src.cli.main', 'monitor', 'start',
                   '--port', str(proxy_port), '--db-path', db_path]
            subprocess.Popen(cmd, start_new_session=True)
            click.echo("✅ 监控服务已在后台启动")
    else:
        # 前台运行
        click.echo("\n📡 设置代理环境变量:")
        click.echo(f"   HTTP_PROXY=http://localhost:{proxy_port}")
        click.echo(f"   HTTPS_PROXY=http://localhost:{proxy_port}")
        click.echo("\n按 Ctrl+C 停止服务\n")

        try:
            server = ProxyServer(proxy_port, db_path)
            server.run_sync()
        except KeyboardInterrupt:
            click.echo("\n⏹  监控服务已停止")


@monitor_group.command()
def stop():
    """停止API监控服务"""
    # TODO: 实现停止后台服务的方法
    # 可以通过pid文件或其他方式管理后台进程
    click.echo("⏹  请手动停止监控服务（按 Ctrl+C 或关闭终端）")


@monitor_group.command()
def status():
    """显示监控服务状态"""
    # 检查进程是否存在
    import psutil
    found = False

    for proc in psutil.process_iter(['pid', 'name', 'cmdline']):
        try:
            cmdline = ' '.join(proc.info['cmdline'] or [])
            if 'claude-monitor' in cmdline and 'monitor start' in cmdline:
                found = True
                click.echo(f"✅ 监控服务正在运行 (PID: {proc.info['pid']})")
                break
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            pass

    if not found:
        click.echo("❌ 监控服务未运行")

    # 显示数据库状态
    try:
        db = APICallDatabase()
        today_usage = db.get_usage_summary('today')
        click.echo(f"\n📊 今日统计:")
        click.echo(f"   API调用: {today_usage['total_calls']} 次")
        click.echo(f"   Token使用: {today_usage['total_tokens']:,}")
        click.echo(f"   费用: ¥{today_usage['total_cost']:.2f}")
        db.close()
    except Exception as e:
        click.echo(f"⚠️  无法访问数据库: {e}")


# 报告命令组
@click.group()
def report_group():
    """报告相关命令"""
    pass


@report_group.command()
@click.option('--period', '-p', type=click.Choice(['today', 'week', 'month']),
              default='today', help='报告周期')
@click.option('--format', '-f', type=click.Choice(['text', 'json', 'html']),
              default='text', help='输出格式')
@click.option('--output', '-o', type=click.Path(), help='输出文件路径')
def generate(period, format, output):
    """生成使用报告"""
    try:
        db = APICallDatabase()
        analyzer = UsageAnalyzer(db)
        report = analyzer.generate_report(period)

        if format == 'json':
            report_text = json.dumps(report, indent=2, ensure_ascii=False, default=str)
        elif format == 'html':
            report_text = _generate_html_report(report)
        else:
            report_text = _format_text_report(report)

        if output:
            with open(output, 'w', encoding='utf-8') as f:
                f.write(report_text)
            click.echo(f"✅ 报告已保存到: {output}")
        else:
            click.echo(report_text)

        db.close()

    except Exception as e:
        click.echo(f"❌ 生成报告失败: {e}")


@report_group.command()
@click.option('--days', '-d', default=30, help='统计天数')
@click.option('--chart', '-c', is_flag=True, help='生成图表')
def stats(days, chart):
    """显示使用统计"""
    try:
        db = APICallDatabase()
        analyzer = UsageAnalyzer(db)

        # 获取统计数据
        daily_usage = analyzer.get_daily_usage(days)
        model_usage = analyzer.get_model_usage()

        if daily_usage.empty:
            click.echo("📭 暂无使用数据")
            return

        # 显示统计
        total_calls = daily_usage['calls'].sum()
        total_tokens = daily_usage['tokens'].sum()
        total_cost = daily_usage['cost'].sum()
        avg_response = daily_usage['avg_response_time'].mean()

        click.echo(f"\n📊 最近{days}天使用统计:")
        click.echo(f"   总调用次数: {total_calls:,}")
        click.echo(f"   总Token数: {total_tokens:,}")
        click.echo(f"   总费用: ¥{total_cost:.2f}")
        click.echo(f"   平均响应时间: {avg_response:.2f}s")

        # 模型使用排行
        if not model_usage.empty:
            click.echo(f"\n🤖 模型使用排行:")
            for _, row in model_usage.head(5).iterrows():
                click.echo(f"   {row['model']}: {row['calls']}次, ¥{row['cost']:.2f}")

        # 生成图表
        if chart:
            chart_path = f"usage_chart_{datetime.now().strftime('%Y%m%d')}.png"
            analyzer.create_usage_chart(chart_path, days)

        db.close()

    except Exception as e:
        click.echo(f"❌ 获取统计失败: {e}")


@report_group.command()
@click.option('--format', '-f', type=click.Choice(['csv', 'json']),
              default='csv', help='导出格式')
@click.option('--output', '-o', type=click.Path(), required=True, help='输出文件路径')
def export(format, output):
    """导出原始数据"""
    try:
        db = APICallDatabase()
        analyzer = UsageAnalyzer(db)

        if format == 'csv':
            analyzer.export_to_csv(output)
        else:
            # JSON导出
            data = {
                'daily_usage': analyzer.get_daily_usage(30).to_dict('records'),
                'model_usage': analyzer.get_model_usage().to_dict('records'),
                'recent_calls': db.get_recent_calls(100)
            }
            with open(output, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2, ensure_ascii=False, default=str)

        click.echo(f"✅ 数据已导出到: {output}")
        db.close()

    except Exception as e:
        click.echo(f"❌ 导出失败: {e}")


# 配置命令组
@click.group()
def config_group():
    """配置相关命令"""
    pass


@config_group.command()
def show():
    """显示当前配置"""
    config = get_config()
    click.echo(config)


@config_group.command()
@click.argument('key')
@click.argument('value')
def set(key, value):
    """设置配置项"""
    config = get_config()

    # 尝试转换值类型
    try:
        # 尝试JSON解析
        value = json.loads(value)
    except json.JSONDecodeError:
        # 保持字符串
        pass

    config.set(key, value)
    config.save()

    click.echo(f"✅ 配置已更新: {key} = {value}")


@config_group.command()
@click.option('--model', '-m', required=True, help='模型名称')
@click.option('--input-price', '-i', type=float, required=True, help='输入价格（每千Token）')
@click.option('--output-price', '-o', type=float, required=True, help='输出价格（每千Token）')
def pricing(model, input_price, output_price):
    """设置模型定价"""
    config = get_config()
    config.update_pricing(model, input_price, output_price)
    config.save()

    click.echo(f"✅ 模型定价已更新:")
    click.echo(f"   {model}:")
    click.echo(f"     输入: ¥{input_price}/1K tokens")
    click.echo(f"     输出: ¥{output_price}/1K tokens")


@config_group.command()
def reset():
    """重置为默认配置"""
    if click.confirm("确定要重置所有配置为默认值吗？"):
        config = get_config()
        config.reset_to_default()
        config.save()
        click.echo("✅ 配置已重置为默认值")


# 辅助函数
def _format_text_report(report):
    """格式化文本报告"""
    text = f"\n📊 ClaudeCode API使用报告 ({report['period']})\n"
    text += f"报告期间: {report['date_range']['start']} 至 {report['date_range']['end']}\n"
    text += "=" * 50 + "\n\n"

    # 摘要
    summary = report['summary']
    text += "📈 使用摘要:\n"
    text += f"  总调用次数: {summary['total_calls']}\n"
    text += f"  总Token数: {summary['total_tokens']:,}\n"
    text += f"  总费用: ¥{summary['total_cost']:.2f}\n"
    text += f"  平均响应时间: {summary['avg_response_time']}s\n"
    text += f"  成功率: {summary['success_rate']}%\n\n"

    # 模型使用
    if report['top_models']:
        text += "🤖 主要使用的模型:\n"
        for model in report['top_models']:
            text += f"  {model['model']}: {model['calls']}次, ¥{model['cost']:.2f}\n"
        text += "\n"

    # 错误分析
    if report['errors']:
        text += "❌ 错误分析:\n"
        for error in report['errors'][:5]:
            text += f"  {error['status_code']}: {error['error_message']} ({error['count']}次)\n"
        text += "\n"

    # 优化建议
    if report['recommendations']:
        text += "💡 优化建议:\n"
        for rec in report['recommendations']:
            text += f"  {rec}\n"

    return text


def _generate_html_report(report):
    """生成HTML格式报告"""
    html = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <meta charset="utf-8">
        <title>ClaudeCode API使用报告</title>
        <style>
            body {{ font-family: Arial, sans-serif; margin: 20px; }}
            .header {{ background: #f0f0f0; padding: 20px; border-radius: 5px; }}
            .section {{ margin: 20px 0; }}
            table {{ border-collapse: collapse; width: 100%; }}
            th, td {{ border: 1px solid #ddd; padding: 8px; text-align: left; }}
            th {{ background-color: #f2f2f2; }}
            .recommendation {{ background: #e8f4fd; padding: 10px; border-left: 4px solid #2196F3; }}
        </style>
    </head>
    <body>
        <div class="header">
            <h1>📊 ClaudeCode API使用报告</h1>
            <p>报告期间: {report['date_range']['start']} 至 {report['date_range']['end']}</p>
        </div>

        <div class="section">
            <h2>📈 使用摘要</h2>
            <table>
                <tr><th>指标</th><th>数值</th></tr>
                <tr><td>总调用次数</td><td>{report['summary']['total_calls']}</td></tr>
                <tr><td>总Token数</td><td>{report['summary']['total_tokens']:,}</td></tr>
                <tr><td>总费用</td><td>¥{report['summary']['total_cost']:.2f}</td></tr>
                <tr><td>平均响应时间</td><td>{report['summary']['avg_response_time']}s</td></tr>
                <tr><td>成功率</td><td>{report['summary']['success_rate']}%</td></tr>
            </table>
        </div>

        <div class="section">
            <h2>💡 优化建议</h2>
            {"".join([f'<div class="recommendation">{rec}</div>' for rec in report['recommendations']])}
        </div>
    </body>
    </html>
    """
    return html