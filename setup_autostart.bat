@echo off
echo 设置ClaudeCode监控开机自启动...

REM 获取当前目录的绝对路径
set MONITOR_DIR=%~dp0

REM 创建启动脚本的快捷方式到启动文件夹
echo 创建开机启动项...
powershell "$s=(New-Object -COM WScript.Shell).CreateShortcut('%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup\ClaudeMonitor.lnk');$s.TargetPath='%MONITOR_DIR%start_monitor.bat';$s.WorkingDirectory='%MONITOR_DIR%';$s.Save()"

REM 询问是否创建环境变量
echo.
set /p SET_ENV=是否创建系统代理环境变量？(y/n):
if /i "%SET_ENV%"=="y" (
    setx HTTP_PROXY "http://localhost:8080" /M
    setx HTTPS_PROXY "http://localhost:8080" /M
    echo 系统代理环境变量已设置
)

echo.
echo ✅ 设置完成！
echo 监控服务将在下次开机时自动启动
echo.
echo 如需取消开机启动，请删除以下快捷方式：
echo %APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup\ClaudeMonitor.lnk
echo.
pause