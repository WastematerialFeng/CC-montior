"""
配置管理模块
"""
import os
import yaml
from pathlib import Path
from typing import Dict, Any, Optional


class Config:
    """配置管理类"""

    DEFAULT_CONFIG = {
        'proxy': {
            'port': 8080,
            'host': 'localhost'
        },
        'database': {
            'path': '~/.claude-monitor/data.db'
        },
        'alerts': {
            'enabled': True,
            'daily_limit': 1000,
            'monthly_cost_limit': 100.0,
            'error_rate_threshold': 10.0
        },
        'pricing': {
            'glm-4': {'input': 0.05, 'output': 0.15},
            'glm-4-turbo': {'input': 0.025, 'output': 0.075},
            'glm-3-turbo': {'input': 0.005, 'output': 0.015},
            'chatglm3': {'input': 0.005, 'output': 0.015}
        },
        'logging': {
            'level': 'INFO',
            'file': '~/.claude-monitor/logs/monitor.log',
            'max_size': '10MB',
            'backup_count': 5
        },
        'display': {
            'currency': 'CNY',
            'date_format': '%Y-%m-%d %H:%M:%S',
            'timezone': 'Asia/Shanghai'
        }
    }

    def __init__(self, config_file: Optional[str] = None):
        """
        初始化配置

        Args:
            config_file: 配置文件路径，如果为None则使用默认路径
        """
        self.config = self.DEFAULT_CONFIG.copy()
        self.config_file = config_file or self._get_default_config_path()
        self.load()

    def _get_default_config_path(self) -> str:
        """获取默认配置文件路径"""
        home = Path.home()
        config_dir = home / '.claude-monitor'
        config_dir.mkdir(exist_ok=True)
        return str(config_dir / 'config.yaml')

    def load(self):
        """加载配置文件"""
        if os.path.exists(self.config_file):
            try:
                with open(self.config_file, 'r', encoding='utf-8') as f:
                    file_config = yaml.safe_load(f)
                    if file_config:
                        self._merge_config(self.config, file_config)
            except Exception as e:
                print(f"⚠️  加载配置文件失败: {e}")
                print("使用默认配置")

    def _merge_config(self, base: Dict, update: Dict):
        """递归合并配置"""
        for key, value in update.items():
            if key in base and isinstance(base[key], dict) and isinstance(value, dict):
                self._merge_config(base[key], value)
            else:
                base[key] = value

    def save(self):
        """保存配置到文件"""
        config_dir = Path(self.config_file).parent
        config_dir.mkdir(parents=True, exist_ok=True)

        with open(self.config_file, 'w', encoding='utf-8') as f:
            yaml.dump(self.config, f, default_flow_style=False, allow_unicode=True)

    def get(self, key: str, default: Any = None) -> Any:
        """
        获取配置值

        Args:
            key: 配置键，支持点分隔的嵌套键，如 'proxy.port'
            default: 默认值

        Returns:
            配置值
        """
        keys = key.split('.')
        value = self.config

        for k in keys:
            if isinstance(value, dict) and k in value:
                value = value[k]
            else:
                return default

        return value

    def set(self, key: str, value: Any):
        """
        设置配置值

        Args:
            key: 配置键，支持点分隔的嵌套键
            value: 配置值
        """
        keys = key.split('.')
        config = self.config

        for k in keys[:-1]:
            if k not in config:
                config[k] = {}
            config = config[k]

        config[keys[-1]] = value

    def get_proxy_port(self) -> int:
        """获取代理端口"""
        return self.get('proxy.port', 8080)

    def get_proxy_host(self) -> str:
        """获取代理主机"""
        return self.get('proxy.host', 'localhost')

    def get_database_path(self) -> str:
        """获取数据库路径"""
        path = self.get('database.path', '~/.claude-monitor/data.db')
        return os.path.expanduser(path)

    def get_alert_config(self) -> Dict:
        """获取告警配置"""
        return self.get('alerts', {})

    def get_pricing_config(self) -> Dict:
        """获取定价配置"""
        return self.get('pricing', {})

    def get_log_config(self) -> Dict:
        """获取日志配置"""
        return self.get('logging', {})

    def is_alert_enabled(self) -> bool:
        """检查是否启用告警"""
        return self.get('alerts.enabled', True)

    def get_daily_limit(self) -> int:
        """获取每日调用限制"""
        return self.get('alerts.daily_limit', 1000)

    def get_monthly_cost_limit(self) -> float:
        """获取每月费用限制"""
        return self.get('alerts.monthly_cost_limit', 100.0)

    def update_pricing(self, model: str, input_price: float, output_price: float):
        """
        更新模型定价

        Args:
            model: 模型名称
            input_price: 输入价格（每千Token）
            output_price: 输出价格（每千Token）
        """
        if 'pricing' not in self.config:
            self.config['pricing'] = {}
        self.config['pricing'][model] = {
            'input': input_price,
            'output': output_price
        }

    def get_model_pricing(self, model: str) -> Optional[Dict]:
        """
        获取模型定价

        Args:
            model: 模型名称

        Returns:
            定价配置，如果不存在返回None
        """
        return self.get(f'pricing.{model}')

    def export_config(self) -> Dict:
        """导出完整配置"""
        return self.config.copy()

    def reset_to_default(self):
        """重置为默认配置"""
        self.config = self.DEFAULT_CONFIG.copy()

    def __str__(self) -> str:
        """返回配置的字符串表示"""
        return yaml.dump(self.config, default_flow_style=False, allow_unicode=True)


# 全局配置实例
_global_config = None


def get_config() -> Config:
    """获取全局配置实例"""
    global _global_config
    if _global_config is None:
        _global_config = Config()
    return _global_config


def init_config(config_file: Optional[str] = None) -> Config:
    """初始化全局配置"""
    global _global_config
    _global_config = Config(config_file)
    return _global_config


def reload_config():
    """重新加载配置"""
    global _global_config
    if _global_config:
        _global_config.load()