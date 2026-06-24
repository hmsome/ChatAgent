"""路由蓝图聚合：app.py 只需从这里导入蓝图统一注册。"""
from .auth import bp as auth_bp
from .agents import bp as agents_bp
from .chat import bp as chat_bp
from .conversations import bp as conversations_bp

__all__ = ["auth_bp", "agents_bp", "chat_bp", "conversations_bp"]
