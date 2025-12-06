@echo off
echo 正在停止ClaudeCode API监控服务...

REM 尝试通过PID文件停止
if exist monitor.pid (
    set /p PID=<monitor.pid
    taskkill /F /PID %PID% 2>nul
    del monitor.pid
)

REM 如果PID方式失败，尝试通过进程名停止
taskkill /F /IM python.exe /FI "WINDOWTITLE eq *claude-monitor*" 2>nul

echo.
echo ✅ 监控服务已停止！
echo.