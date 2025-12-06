@echo off
echo ============================================
echo   ClaudeCode API监控启动器
echo ============================================
echo.

REM 检查是否已安装依赖
python -c "import mitmproxy" 2>nul
if errorlevel 1 (
    echo 正在安装依赖...
    pip install -r requirements.txt
    if errorlevel 1 (
        echo 错误：依赖安装失败！
        pause
        exit /b 1
    )
)

REM 启动监控服务
echo.
echo 正在启动API监控服务...
echo 端口：8080
echo.

REM 后台启动监控
start /B python -m src.cli.main monitor start --daemon

REM 等待服务启动
timeout /t 2 /nobreak >nul

REM 设置代理环境变量（当前会话）
echo 设置代理环境变量...
set HTTP_PROXY=http://localhost:8080
set HTTPS_PROXY=http://localhost:8080

echo.
echo ✅ 监控服务已启动！
echo.
echo 现在您可以使用ClaudeCode了，所有API调用都会被自动记录
echo.
echo 查看使用统计：claude-monitor dashboard
echo 停止监控：taskkill /f /im python.exe
echo.
pause