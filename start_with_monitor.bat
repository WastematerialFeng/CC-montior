@echo off
setlocal enabledelayedexpansion

echo ============================================
echo   ClaudeCode 一键启动监控 + Claude
echo ============================================
echo.

REM 获取脚本所在目录
set SCRIPT_DIR=%~dp0
cd /d "%SCRIPT_DIR%"

REM 检查Python是否安装
python --version >nul 2>&1
if errorlevel 1 (
    echo [错误] 未找到Python，请先安装Python
    pause
    exit /b 1
)

REM 检查并安装依赖
echo [1/3] 检查依赖...
python -c "import mitmproxy, click, yaml, pandas" >nul 2>&1
if errorlevel 1 (
    echo 正在安装必要依赖...
    pip install -r requirements.txt
    if errorlevel 1 (
        echo [错误] 依赖安装失败！
        pause
        exit /b 1
    )
)
echo ✓ 依赖检查完成

REM 检查监控是否已运行
echo [2/3] 检查监控服务...
netstat -an | findstr ":8080" >nul 2>&1
if not errorlevel 1 (
    echo ✓ 监控服务已在运行
) else (
    echo 启动监控服务...
    start /B python -m src.cli.main monitor start --daemon
    timeout /t 3 /nobreak >nul
    echo ✓ 监控服务已启动
)

REM 设置环境变量
echo [3/3] 设置代理环境变量...
set HTTP_PROXY=http://localhost:8080
set HTTPS_PROXY=http://localhost:8080
echo ✓ 代理已设置

echo.
echo ============================================
echo ✅ 准备就绪！现在可以使用Claude了
echo ============================================
echo.
echo 提示：
echo - 查看使用统计: python -m src.cli.main dashboard
echo - 停止监控: stop_monitor.bat
echo.
%COMSPEC% /k