@echo off
REM ClaudeCode包装脚本 - 自动启动监控并运行claude

REM 检查监控是否已运行
netstat -an | findstr ":8080" >nul
if errorlevel 1 (
    echo 监控服务未运行，正在启动...
    call start_monitor.bat
    timeout /t 3 /nobreak >nul
)

REM 运行claude命令
claude %*