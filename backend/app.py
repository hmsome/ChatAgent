"""Flask 应用入口。

整体架构是经典 MVC：
    Model    —— models.py（SQLAlchemy 模型）
    View     —— frontend/ 下的 HTML 页面（前后端分离）
    Controller —— routes/ 下的视图函数（接收请求、调用模型、返回 JSON）

启动：python app.py
    首次启动会自动建表并写入一个内置的「通用助手」默认智能体。
    host=0.0.0.0 让局域网内其他设备（含手机）也能访问。
"""
from flask import Flask

from config import Config
from extensions import db, cors
from models import User, Agent, Conversation, Message  # noqa: F401  显式导入，便于 create_all 建表
from routes import auth_bp, agents_bp, chat_bp, conversations_bp


def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    # 前后端分离：允许前端任意源通过 AJAX 访问 /api/*
    cors.init_app(app, resources={r"/api/*": {"origins": "*"}})
    db.init_app(app)

    app.register_blueprint(auth_bp)
    app.register_blueprint(agents_bp)
    app.register_blueprint(chat_bp)
    app.register_blueprint(conversations_bp)
    return app


app = create_app()


def init_db():
    """建表 + 写入内置默认智能体（幂等，多次执行不会重复插入）"""
    db.create_all()
    if not Agent.query.filter_by(is_default=True).first():
        db.session.add(Agent(
            name="通用助手",
            description="一个友好的默认智能体，能回答各类问题、写文案、做翻译。",
            avatar_color="#5b8def",
            system_prompt="你是一个友好、专业的AI助手。请用简洁清晰的中文回答用户。",
            is_default=True,
            owner_id=None,
        ))
        db.session.commit()


@app.shell_context_processor
def make_shell_context():
    """flask shell 时方便直接用 db / 各模型"""
    return {"db": db, "User": User, "Agent": Agent,
            "Conversation": Conversation, "Message": Message}


if __name__ == "__main__":
    with app.app_context():
        init_db()
    # debug=True 便于开发期定位问题；上线时应改为 False
    app.run(host="0.0.0.0", port=5000, debug=True)
