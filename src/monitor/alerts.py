"""
告警模块 - 处理使用量告警
"""
from datetime import datetime, date
from typing import Dict, List, Optional
from .database import APICallDatabase
from ..config.settings import get_config


class Alert:
    """告警基类"""
    def __init__(self, name: str, message: str, level: str = 'warning'):
        self.name = name
        self.message = message
        self.level = level  # info, warning, error, critical
        self.timestamp = datetime.now()

    def __str__(self):
        level_symbol = {
            'info': 'ℹ️',
            'warning': '⚠️',
            'error': '❌',
            'critical': '🚨'
        }.get(self.level, 'ℹ️')
        return f"{level_symbol} [{self.timestamp.strftime('%H:%M:%S')}] {self.message}"


class AlertManager:
    """告警管理器"""

    def __init__(self, db: APICallDatabase):
        self.db = db
        self.config = get_config()
        self.alerts: List[Alert] = []
        self.daily_stats_cache = {}

    def check_alerts(self, call_data: Dict):
        """检查并触发告警"""
        # 检查每日调用限制
        self._check_daily_limit(call_data)

        # 检查月度费用限制
        self._check_monthly_cost(call_data)

        # 检查错误率
        self._check_error_rate(call_data)

        # 检查异常使用模式
        self._check_usage_pattern(call_data)

    def _check_daily_limit(self, call_data: Dict):
        """检查每日调用限制"""
        if not self.config.is_alert_enabled():
            return

        daily_limit = self.config.get_daily_limit()
        if daily_limit <= 0:
            return

        # 获取今日调用次数
        today_usage = self.db.get_usage_summary('today')
        today_calls = today_usage['total_calls']

        # 在不同阈值触发告警
        thresholds = [0.9, 0.95, 1.0]
        for threshold in thresholds:
            if today_calls >= int(daily_limit * threshold):
                alert_level = 'critical' if threshold >= 1.0 else 'warning'
                alert = Alert(
                    name='daily_limit',
                    message=f"今日API调用已达到 {int(threshold * 100)}% ({today_calls}/{daily_limit})",
                    level=alert_level
                )
                self._trigger_alert(alert)

    def _check_monthly_cost(self, call_data: Dict):
        """检查月度费用限制"""
        if not self.config.is_alert_enabled():
            return

        monthly_limit = self.config.get_monthly_cost_limit()
        if monthly_limit <= 0:
            return

        # 获取本月费用
        monthly_usage = self.db.get_usage_summary('month')
        monthly_cost = monthly_usage['total_cost']

        # 在不同阈值触发告警
        thresholds = [0.8, 0.9, 1.0]
        for threshold in thresholds:
            if monthly_cost >= monthly_limit * threshold:
                alert_level = 'critical' if threshold >= 1.0 else 'warning'
                alert = Alert(
                    name='monthly_cost',
                    message=f"本月费用已达到 {int(threshold * 100)}% (¥{monthly_cost:.2f}/¥{monthly_limit:.2f})",
                    level=alert_level
                )
                self._trigger_alert(alert)

    def _check_error_rate(self, call_data: Dict):
        """检查API错误率"""
        if not self.config.is_alert_enabled():
            return

        # 获取今日错误率
        today_usage = self.db.get_usage_summary('today')
        error_rate = today_usage.get('error_rate', 0)

        # 错误率阈值
        error_threshold = self.config.get('alerts.error_rate_threshold', 10.0)

        if error_rate > error_threshold:
            alert = Alert(
                name='error_rate',
                message=f"今日API错误率过高: {error_rate:.1f}% (阈值: {error_threshold}%)",
                level='warning'
            )
            self._trigger_alert(alert)

    def _check_usage_pattern(self, call_data: Dict):
        """检查异常使用模式"""
        if not self.config.is_alert_enabled():
            return

        # 检查单次调用Token是否异常
        total_tokens = call_data.get('total_tokens', 0)
        if total_tokens > 10000:  # 单次调用超过10000个Token
            alert = Alert(
                name='large_request',
                message=f"检测到异常大的请求: {total_tokens:,} tokens",
                level='info'
            )
            self._trigger_alert(alert)

        # 检查响应时间是否异常
        response_time = call_data.get('response_time', 0)
        if response_time > 30:  # 响应时间超过30秒
            alert = Alert(
                name='slow_response',
                message=f"API响应时间过长: {response_time:.1f}秒",
                level='warning'
            )
            self._trigger_alert(alert)

    def _trigger_alert(self, alert: Alert):
        """触发告警"""
        # 避免重复告警（5分钟内相同告警只触发一次）
        recent_threshold = 300  # 5分钟
        now = datetime.now()

        # 检查是否有相同的近期告警
        for existing_alert in self.alerts[-20:]:  # 只检查最近20个告警
            if (existing_alert.name == alert.name and
                (now - existing_alert.timestamp).seconds < recent_threshold):
                return  # 已有相同告警，跳过

        # 添加到告警列表
        self.alerts.append(alert)

        # 显示告警
        print(f"\n{alert}\n")

        # 可以在这里添加其他通知方式（邮件、消息等）

    def get_recent_alerts(self, count: int = 10) -> List[Alert]:
        """获取最近的告警"""
        return self.alerts[-count:]

    def get_alerts_by_level(self, level: str) -> List[Alert]:
        """获取指定级别的告警"""
        return [alert for alert in self.alerts if alert.level == level]

    def clear_old_alerts(self, hours: int = 24):
        """清除旧的告警记录"""
        now = datetime.now()
        self.alerts = [
            alert for alert in self.alerts
            if (now - alert.timestamp).seconds < hours * 3600
        ]

    def get_alert_summary(self) -> Dict:
        """获取告警摘要"""
        if not self.alerts:
            return {
                'total': 0,
                'by_level': {},
                'recent': []
            }

        summary = {
            'total': len(self.alerts),
            'by_level': {},
            'recent': []
        }

        # 按级别统计
        for alert in self.alerts:
            level = alert.level
            if level not in summary['by_level']:
                summary['by_level'][level] = 0
            summary['by_level'][level] += 1

        # 最近的告警
        summary['recent'] = [
            {
                'name': alert.name,
                'message': alert.message,
                'level': alert.level,
                'timestamp': alert.timestamp.isoformat()
            }
            for alert in self.alerts[-5:]
        ]

        return summary


class EmailNotifier:
    """邮件通知器（可选实现）"""

    def __init__(self, smtp_config: Dict):
        self.smtp_config = smtp_config

    def send_alert(self, alert: Alert):
        """发送告警邮件"""
        # TODO: 实现邮件发送逻辑
        pass


class WebhookNotifier:
    """Webhook通知器（可选实现）"""

    def __init__(self, webhook_url: str):
        self.webhook_url = webhook_url

    def send_alert(self, alert: Alert):
        """发送Webhook通知"""
        # TODO: 实现Webhook发送逻辑
        import requests

        payload = {
            'alert': alert.name,
            'message': alert.message,
            'level': alert.level,
            'timestamp': alert.timestamp.isoformat()
        }

        try:
            requests.post(self.webhook_url, json=payload, timeout=5)
        except Exception as e:
            print(f"发送Webhook通知失败: {e}")