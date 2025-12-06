"""
ClaudeCode API监控工具安装脚本
"""
from setuptools import setup, find_packages
from pathlib import Path

# 读取README文件
readme_file = Path(__file__).parent / "README.md"
long_description = readme_file.read_text(encoding='utf-8') if readme_file.exists() else ""

# 读取requirements文件
requirements_file = Path(__file__).parent / "requirements.txt"
requirements = []
if requirements_file.exists():
    with open(requirements_file, encoding='utf-8') as f:
        requirements = [
            line.strip()
            for line in f
            if line.strip() and not line.startswith('#')
        ]

# 分离核心依赖和可选依赖
install_requires = [req for req in requirements if not any(x in req for x in ['pytest', 'black', 'flake8', 'mypy'])]
extras_require = {
    'dev': [req for req in requirements if any(x in req for x in ['pytest', 'black', 'flake8', 'mypy'])],
    'rich': ['rich>=13.0.0'],
}

setup(
    name="claude-code-monitor",
    version="1.0.0",
    author="ClaudeCode Monitor Team",
    author_email="support@claude-monitor.com",
    description="监控ClaudeCode通过智谱AI API的使用情况",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://github.com/claude-monitor/claude-code-monitor",
    packages=find_packages(),
    classifiers=[
        "Development Status :: 4 - Beta",
        "Intended Audience :: Developers",
        "Topic :: Software Development :: Libraries :: Python Modules",
        "Topic :: Internet :: WWW/HTTP :: Proxy Servers",
        "License :: OSI Approved :: MIT License",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Operating System :: OS Independent",
    ],
    python_requires=">=3.8",
    install_requires=install_requires,
    extras_require=extras_require,
    entry_points={
        'console_scripts': [
            'claude-monitor=src.cli.main:cli',
        ],
    },
    include_package_data=True,
    package_data={
        '': ['config/*.yaml', 'data/*.db'],
    },
    zip_safe=False,
    keywords=[
        'claude', 'claudecode', 'api', 'monitor', 'zhipuai', 'token', 'usage',
        'proxy', 'analytics', 'reporting'
    ],
    project_urls={
        'Bug Reports': 'https://github.com/claude-monitor/claude-code-monitor/issues',
        'Source': 'https://github.com/claude-monitor/claude-code-monitor',
        'Documentation': 'https://claude-monitor.readthedocs.io/',
    },
)