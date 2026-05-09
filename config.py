"""
配置文件
"""
import os

# 项目根目录
PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))

# 报告输出目录
REPORTS_DIR = os.path.join(PROJECT_ROOT, "reports")

# 支持的简历格式
SUPPORTED_RESUME_FORMATS = [".pdf", ".docx", ".txt"]

# 默认语言
DEFAULT_LANGUAGE = "zh-CN"

# Agent配置
AGENT_CONFIG = {
    "model": "claude-opus-4-6",  # 可根据需要调整
    "temperature": 0.7,
    "max_tokens": 4096
}
