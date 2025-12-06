"""
安装ClaudeCode监控为Windows服务
需要管理员权限运行
"""
import os
import sys
import win32service
import win32serviceutil
import win32event
import servicemanager
import subprocess
from pathlib import Path

class ClaudeMonitorService(win32serviceutil.ServiceFramework):
    _svc_name_ = "ClaudeCodeMonitor"
    _svc_display_name_ = "ClaudeCode API Monitor"
    _svc_description_ = "监控ClaudeCode的API使用情况"

    def __init__(self, args):
        win32serviceutil.ServiceFramework.__init__(self, args)
        self.hWaitStop = win32event.CreateEvent(None, 0, 0, None)
        self.process = None

    def SvcStop(self):
        self.ReportServiceStatus(win32service.SERVICE_STOP_PENDING)
        win32event.SetEvent(self.hWaitStop)
        if self.process:
            self.process.terminate()
        servicemanager.LogMsg(
            servicemanager.EVENTLOG_INFORMATION_TYPE,
            servicemanager.PYS_SERVICE_STOPPED,
            (self._svc_name_, '')
        )

    def SvcDoRun(self):
        # 获取脚本目录
        script_dir = Path(__file__).parent
        os.chdir(script_dir)

        # 启动监控服务
        servicemanager.LogMsg(
            servicemanager.EVENTLOG_INFORMATION_TYPE,
            servicemanager.PYS_SERVICE_STARTED,
            (self._svc_name_, '')
        )

        self.process = subprocess.Popen([
            sys.executable, '-m', 'src.cli.main', 'monitor', 'start'
        ])

        # 等待停止信号
        win32event.WaitForSingleObject(self.hWaitStop, win32event.INFINITE)

if __name__ == '__main__':
    if len(sys.argv) == 1:
        servicemanager.Initialize()
        servicemanager.PrepareToHostSingle(ClaudeMonitorService)
        servicemanager.StartServiceCtrlDispatcher()
    else:
        win32serviceutil.HandleCommandLine(ClaudeMonitorService)