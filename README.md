# ClaudeCode API Token监控工具

[![Python Version](https://img.shields.io/badge/python-3.8+-blue.svg)](https://python.org)
[![License](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)
[![PyPI Version](https://img.shields.io/badge/pypi-1.0.0-orange.svg)](https://pypi.org/project/claude-code-monitor/)

一个专为ClaudeCode设计的API Token监控工具，通过透明代理方式监控和分析智谱AI API的使用情况，包括Token消耗、费用统计、使用趋势分析等功能。

## ✨ 主要功能

- 🔍 **实时监控**: 透明代理所有API调用，不影响ClaudeCode正常使用
- 📊 **详细统计**: Token使用量、调用次数、费用、响应时间等全方位统计
- 📈 **趋势分析**: 每日/周/月使用趋势，预测月度费用
- ⚠️ **智能告警**: 使用量超限、错误率过高等自动告警
- 📝 **丰富报告**: 支持文本、JSON、HTML格式的使用报告
- 📊 **可视化**: 自动生成使用情况图表
- 🔧 **灵活配置**: 支持自定义定价、告警阈值等

## 🚀 快速开始

### 安装

```bash
# 从源码安装
git clone https://github.com/claude-monitor/claude-code-monitor.git
cd claude-code-monitor
pip install -e .

# 或者直接从PyPI安装
pip install claude-code-monitor
```

### 初始化

```bash
# 初始化监控系统
claude-monitor init
```

### 启动监控

```bash
# 启动监控服务
claude-monitor start

# 新开终端，设置代理环境变量
export HTTP_PROXY=http://localhost:8080
export HTTPS_PROXY=http://localhost:8080

# Windows用户
set HTTP_PROXY=http://localhost:8080
set HTTPS_PROXY=http://localhost:8080
```

### 使用ClaudeCode

现在正常使用ClaudeCode，所有API调用都会被自动记录：

```bash
claude "帮助我写一个Python脚本"
```

### 查看统计

```bash
# 查看今日使用情况
claude-monitor report --period today

# 查看使用仪表板
claude-monitor dashboard

# 生成月度报告
claude-monitor report --period month --format html --output report.html
```

## 📖 详细使用

### 监控命令

```bash
# 启动监控服务
claude-monitor monitor start [--port 8080] [--daemon]

# 停止监控服务
claude-monitor monitor stop

# 查看监控状态
claude-monitor monitor status
```

### 报告命令

```bash
# 生成使用报告
claude-monitor report generate --period [today|week|month] --format [text|json|html]

# 显示使用统计
claude-monitor report stats [--days 30] [--chart]

# 导出原始数据
claude-monitor report export --format [csv|json] --output data.csv
```

### 配置命令

```bash
# 查看当前配置
claude-monitor config show

# 设置配置项
claude-monitor config set alerts.daily_limit 500

# 设置模型定价
claude-monitor config pricing --model glm-4 --input-price 0.05 --output-price 0.15

# 重置配置
claude-monitor config reset
```

## ⚙️ 配置说明

配置文件位置：`~/.claude-monitor/config.yaml`

```yaml
# 代理配置
proxy:
  port: 8080
  host: localhost

# 告警配置
alerts:
  enabled: true
  daily_limit: 1000
  monthly_cost_limit: 100.0

# 模型定价（每千Token价格）
pricing:
  glm-4:
    input: 0.05
    output: 0.15
  glm-4-turbo:
    input: 0.025
    output: 0.075
```

## 📊 功能展示

### 实时监控日志

```
[14:30:25] ✓ glm-4 - Tokens: 1,250 - Cost: ¥0.1875 - Time: 1250ms
[14:31:02] ✓ glm-4 - Tokens: 3,450 - Cost: ¥0.5175 - Time: 2100ms
```

### 使用报告示例

```
📊 ClaudeCode API使用报告 (week)
报告期间: 2024-01-15 至 2024-01-22
==================================================

📈 使用摘要:
  总调用次数: 156
  总Token数: 125,600
  总费用: ¥18.84
  平均响应时间: 1.85s
  成功率: 99.36%

🤖 主要使用的模型:
  glm-4: 120次, ¥15.23
  glm-4-turbo: 36次, ¥3.61

💡 优化建议:
  ⚙️ 大部分费用来自 glm-4 模型，考虑是否可以使用更经济的模型
  ✅ 使用情况正常，继续保持！
```

## 🔧 高级功能

### 后台运行

```bash
# Linux/Mac - 后台运行
claude-monitor start --daemon

# Windows - 后台运行
claude-monitor start --daemon
```

### 数据可视化

```bash
# 生成使用趋势图表
claude-monitor report stats --days 30 --chart

# 图表将保存为 usage_chart_YYYYMMDD.png
```

### 自定义告警

```bash
# 设置每日调用上限
claude-monitor config set alerts.daily_limit 500

# 设置月度费用上限
claude-monitor config set alerts.monthly_cost_limit 50.0

# 启用/禁用告警
claude-monitor config set alerts.enabled true
```

## 🛠️ 开发

### 环境设置

```bash
# 克隆仓库
git clone https://github.com/claude-monitor/claude-code-monitor.git
cd claude-code-monitor

# 创建虚拟环境
python -m venv venv
source venv/bin/activate  # Linux/Mac
venv\Scripts\activate  # Windows

# 安装依赖
pip install -e ".[dev]"
```

### 运行测试

```bash
# 运行所有测试
pytest

# 运行测试并生成覆盖率报告
pytest --cov=src tests/
```

### 代码格式化

```bash
# 格式化代码
black src/ tests/

# 检查代码风格
flake8 src/ tests/

# 类型检查
mypy src/
```

## 🤝 贡献

欢迎提交Issue和Pull Request！

1. Fork本仓库
2. 创建特性分支 (`git checkout -b feature/AmazingFeature`)
3. 提交更改 (`git commit -m 'Add some AmazingFeature'`)
4. 推送到分支 (`git push origin feature/AmazingFeature`)
5. 开启Pull Request

## 📄 许可证

本项目采用MIT许可证 - 查看 [LICENSE](LICENSE) 文件了解详情。

## 🙏 致谢

- [mitmproxy](https://mitmproxy.org/) - 强大的HTTP代理工具
- [Click](https://click.palletsprojects.com/) - 优雅的命令行界面
- [Pandas](https://pandas.pydata.org/) - 数据分析利器
- [Matplotlib](https://matplotlib.org/) - 数据可视化

## 📞 支持

- 🐛 [报告Bug](https://github.com/claude-monitor/claude-code-monitor/issues)
- 💡 [功能建议](https://github.com/claude-monitor/claude-code-monitor/issues)
- 📧 [邮件支持](mailto:support@claude-monitor.com)
- 📖 [文档](https://claude-monitor.readthedocs.io/)

---

⭐ 如果这个工具对你有帮助，请给个Star支持一下！