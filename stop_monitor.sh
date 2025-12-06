#!/bin/bash

echo "正在停止ClaudeCode API监控服务..."

# 通过PID文件停止
if [ -f monitor.pid ]; then
    PID=$(cat monitor.pid)
    kill -9 $PID 2>/dev/null
    rm -f monitor.pid
    echo "已通过PID停止服务"
fi

# 备用方案：查找并停止监控进程
pkill -f "claude-monitor" 2>/dev/null
pkill -f "src.cli.main monitor start" 2>/dev/null

echo
echo "✅ 监控服务已停止！"