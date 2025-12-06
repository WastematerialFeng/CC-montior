"""
HTTP代理模块 - 拦截和记录API调用
"""
import json
import time
import uuid
from datetime import datetime
from typing import Dict, Optional

from mitmproxy import http
from mitmproxy.tools.dump import DumpMaster
from mitmproxy.options import Options
import asyncio

from .database import APICallDatabase
from .alerts import AlertManager


class ZhipuAPIInterceptor:
    """智谱AI API拦截器"""

    def __init__(self, db: APICallDatabase, alert_manager: Optional[AlertManager] = None):
        self.db = db
        self.alert_manager = alert_manager
        self.pricing = {
            'glm-4': {'input': 0.05, 'output': 0.15},  # 每千Token价格（元）
            'glm-4-turbo': {'input': 0.025, 'output': 0.075},
            'glm-3-turbo': {'input': 0.005, 'output': 0.015},
            'chatglm3': {'input': 0.005, 'output': 0.015}
        }

    def request(self, flow: http.HTTPFlow) -> None:
        """处理请求"""
        # 只处理智谱AI的API请求
        if "open.bigmodel.cn" not in flow.request.pretty_host:
            return

        # 为请求添加唯一ID
        request_id = str(uuid.uuid4())
        flow.request.headers["x-monitor-request-id"] = request_id

        # 记录请求开始时间
        flow.request.headers["x-monitor-start-time"] = str(time.time())

    def response(self, flow: http.HTTPFlow) -> None:
        """处理响应"""
        # 只处理智谱AI的API响应
        if "open.bigmodel.cn" not in flow.request.pretty_host:
            return

        # 获取请求信息
        request_id = flow.request.headers.get("x-monitor-request-id", "")
        start_time = float(flow.request.headers.get("x-monitor-start-time", time.time()))
        response_time = time.time() - start_time

        # 解析响应
        try:
            response_data = json.loads(flow.response.text)
        except json.JSONDecodeError:
            response_data = {}

        # 解析请求
        try:
            request_data = json.loads(flow.request.text)
        except json.JSONDecodeError:
            request_data = {}

        # 提取模型信息
        model = self._extract_model(request_data, response_data)

        # 提取Token使用量
        usage = self._extract_usage(response_data)

        # 计算费用
        cost = self._calculate_cost(model, usage)

        # 构建记录数据
        call_data = {
            'request_id': request_id,
            'timestamp': datetime.now(),
            'endpoint': flow.request.path,
            'model': model,
            'input_tokens': usage.get('input_tokens', 0),
            'output_tokens': usage.get('output_tokens', 0),
            'total_tokens': usage.get('total_tokens', 0),
            'cost': cost,
            'status_code': flow.response.status_code,
            'response_time': response_time,
            'error_message': response_data.get('error', {}).get('message') if flow.response.status_code != 200 else None,
            'raw_response': response_data
        }

        # 保存到数据库
        self.db.insert_api_call(call_data)

        # 检查告警
        if self.alert_manager:
            self.alert_manager.check_alerts(call_data)

        # 打印日志
        self._log_call(call_data)

    def _extract_model(self, request_data: Dict, response_data: Dict) -> Optional[str]:
        """从请求或响应中提取模型名称"""
        # 尝试从请求中提取
        if 'model' in request_data:
            return request_data['model']

        # 尝试从响应中提取
        if 'model' in response_data:
            return response_data['model']

        # 尝试从响应的usage中提取
        if 'usage' in response_data and 'model' in response_data['usage']:
            return response_data['usage']['model']

        # 默认值
        return 'unknown'

    def _extract_usage(self, response_data: Dict) -> Dict:
        """从响应中提取Token使用量"""
        # 智谱AI的usage字段可能在不同位置
        usage = {}

        # 直接在响应根级别的usage
        if 'usage' in response_data:
            usage_data = response_data['usage']
            usage.update({
                'input_tokens': usage_data.get('prompt_tokens', 0),
                'output_tokens': usage_data.get('completion_tokens', 0),
                'total_tokens': usage_data.get('total_tokens', 0)
            })

        # 在choices中的usage
        elif 'choices' in response_data and response_data['choices']:
            choice = response_data['choices'][0]
            if 'usage' in choice:
                usage_data = choice['usage']
                usage.update({
                    'input_tokens': usage_data.get('prompt_tokens', 0),
                    'output_tokens': usage_data.get('completion_tokens', 0),
                    'total_tokens': usage_data.get('total_tokens', 0)
                })

        # 如果没有usage信息，尝试估算
        if not usage.get('total_tokens'):
            # 简单的估算：基于响应长度
            response_text = response_data.get('choices', [{}])[0].get('message', {}).get('content', '')
            estimated_tokens = len(response_text) // 4  # 大约4个字符一个token
            usage['total_tokens'] = estimated_tokens
            usage['input_tokens'] = estimated_tokens // 2  # 粗略估算
            usage['output_tokens'] = estimated_tokens // 2

        return usage

    def _calculate_cost(self, model: str, usage: Dict) -> float:
        """计算API调用费用"""
        if not model or model not in self.pricing:
            return 0.0

        pricing = self.pricing[model]
        input_cost = (usage.get('input_tokens', 0) / 1000) * pricing['input']
        output_cost = (usage.get('output_tokens', 0) / 1000) * pricing['output']

        return round(input_cost + output_cost, 4)

    def _log_call(self, call_data: Dict):
        """打印调用日志"""
        status = "✓" if call_data['status_code'] == 200 else "✗"
        tokens = call_data['total_tokens']
        cost = call_data['cost']
        time_ms = round(call_data['response_time'] * 1000)
        model = call_data['model'] or 'unknown'

        print(f"[{call_data['timestamp'].strftime('%H:%M:%S')}] "
              f"{status} {model} - "
              f"Tokens: {tokens:,} - "
              f"Cost: ¥{cost:.4f} - "
              f"Time: {time_ms}ms")


class ProxyServer:
    """代理服务器"""

    def __init__(self, port: int = 8080, db_path: str = "data/api_monitoring.db"):
        self.port = port
        self.db = APICallDatabase(db_path)
        self.alert_manager = AlertManager(self.db)
        self.interceptor = ZhipuAPIInterceptor(self.db, self.alert_manager)
        self.master = None
        self.loop = None

    async def start(self):
        """启动代理服务器"""
        # 配置mitmproxy选项
        opts = Options(
            listen_port=self.port,
            mode=["regular"],  # regular HTTP proxy mode
            certs=[],
            ssl_insecure=True,  # 不验证SSL证书
            keep_host_header=True
        )

        # 创建master
        self.master = DumpMaster(opts)
        self.master.addons.add(self.interceptor)

        print(f"🚀 代理服务器已启动，监听端口 {self.port}")
        print(f"请设置环境变量：")
        print(f"  HTTP_PROXY=http://localhost:{self.port}")
        print(f"  HTTPS_PROXY=http://localhost:{self.port}")
        print("\n按 Ctrl+C 停止服务器\n")

        # 启动事件循环
        await self.master.run()

    def stop(self):
        """停止代理服务器"""
        if self.master:
            self.master.shutdown()
        print("\n⏹  代理服务器已停止")

    def run_sync(self):
        """同步运行服务器"""
        try:
            # 在新的事件循环中运行
            self.loop = asyncio.new_event_loop()
            asyncio.set_event_loop(self.loop)
            self.loop.run_until_complete(self.start())
        except KeyboardInterrupt:
            self.stop()
        finally:
            if self.loop:
                self.loop.close()
            self.db.close()


# 便捷函数
def run_proxy(port: int = 8080, db_path: str = "data/api_monitoring.db"):
    """运行代理服务器"""
    server = ProxyServer(port, db_path)
    server.run_sync()


if __name__ == "__main__":
    # 直接运行此文件时启动代理
    import argparse

    parser = argparse.ArgumentParser(description="智谱AI API监控代理")
    parser.add_argument("--port", type=int, default=8080, help="代理服务器端口")
    parser.add_argument("--db-path", type=str, default="data/api_monitoring.db", help="数据库路径")

    args = parser.parse_args()

    run_proxy(args.port, args.db_path)