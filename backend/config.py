"""应用配置：统一从 .env 读取，避免硬编码。"""
import os
from dotenv import load_dotenv

# 从同目录的 .env 加载环境变量
load_dotenv()


class Config:
    # ---- 中转站大模型 API（Anthropic Messages 兼容格式）----
    LLM_BASE_URL = os.getenv("LLM_BASE_URL", "https://api.zhangsan.cool").rstrip("/")
    LLM_AUTH_TOKEN = os.getenv("LLM_AUTH_TOKEN", "")
    LLM_CHAT_MODEL = os.getenv("LLM_CHAT_MODEL", "deepseek-v4-flash")
    LLM_IMAGE_MODEL = os.getenv("LLM_IMAGE_MODEL", "auto-image")

    # ---- Flask ----
    SECRET_KEY = os.getenv("FLASK_SECRET_KEY", "dev-secret-change-me")

    # ---- 数据库（SQLite，轻量级，文件落在 instance/site.db）----
    SQLALCHEMY_DATABASE_URI = "sqlite:///site.db"
    SQLALCHEMY_TRACK_MODIFICATIONS = False
