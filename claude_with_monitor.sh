#!/bin/bash
# ClaudeCode包装脚本 - 自动启动监控并运行claude

# 检查监控是否已运行
if ! netstat -tuln | grep -q ":8080 "; then
    echo "监控服务未运行，正在启动..."
    ./start_monitor.sh
    sleep 3
fi

# 设置代理并运行claude
HTTP_PROXY=http://localhost:8080
HTTPS_PROXY=http://localhost:8080
export HTTP_PROXY HTTPS_PROXY

# 运行claude命令
claude "$@"