#!/bin/bash

echo "============================================"
echo "  ClaudeCode API监控启动器"
echo "============================================"
echo

# 检查是否已安装依赖
python -c "import mitmproxy" 2>/dev/null
if [ $? -ne 0 ]; then
    echo "正在安装依赖..."
    pip install -r requirements.txt
    if [ $? -ne 0 ]; then
        echo "错误：依赖安装失败！"
        exit 1
    fi
fi

# 启动监控服务
echo
echo "正在启动API监控服务..."
echo "端口：8080"
echo

# 后台启动监控
nohup python -m src.cli.main monitor start --daemon > monitor.log 2>&1 &
MONITOR_PID=$!

# 等待服务启动
sleep 2

# 设置代理环境变量
echo "设置代理环境变量..."
export HTTP_PROXY=http://localhost:8080
export HTTPS_PROXY=http://localhost:8080

echo
echo "✅ 监控服务已启动！"
echo "PID: $MONITOR_PID"
echo
echo "现在您可以使用ClaudeCode了，所有API调用都会被自动记录"
echo
echo "查看使用统计：claude-monitor dashboard"
echo "停止监控：kill $MONITOR_PID"
echo "查看日志：tail -f monitor.log"
echo

# 将PID保存到文件
echo $MONITOR_PID > monitor.pid
echo "PID已保存到 monitor.pid"