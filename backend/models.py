"""数据库模型（User / Agent / Conversation / Message 四张表）。

表关系：
    User 1 ── n Agent        （用户自建的智能体；默认智能体 owner_id 为空）
    User 1 ── n Conversation （一个用户多个会话）
    Agent 1 ── n Conversation（一个智能体可被多次开启会话）
    Conversation 1 ── n Message
"""
from datetime import datetime
from extensions import db
from werkzeug.security import generate_password_hash, check_password_hash


class User(db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)  # 只存哈希，不存明文
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def set_password(self, password):
        """注册时：明文 -> 哈希"""
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        """登录时：校验明文是否匹配哈希"""
        return check_password_hash(self.password_hash, password)

    def to_dict(self):
        return {"id": self.id, "username": self.username}


class Agent(db.Model):
    __tablename__ = "agents"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    description = db.Column(db.String(255), default="")
    # 头像：MVP 用首字母+色块，所以只存一个颜色；后续可换成 auto-image 生成的图片地址
    avatar_color = db.Column(db.String(16), default="#5b8def")
    system_prompt = db.Column(db.Text, default="")  # 新建智能体的核心 —— 一段系统提示词
    is_default = db.Column(db.Boolean, default=False)  # 全局默认智能体（内置）
    owner_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "avatar_color": self.avatar_color,
            "system_prompt": self.system_prompt,
            "is_default": self.is_default,
            "owner_id": self.owner_id,
        }


class Conversation(db.Model):
    __tablename__ = "conversations"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    agent_id = db.Column(db.Integer, db.ForeignKey("agents.id"), nullable=False)
    title = db.Column(db.String(255), default="新对话")
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            "id": self.id,
            "user_id": self.user_id,
            "agent_id": self.agent_id,
            "title": self.title,
        }


class Message(db.Model):
    __tablename__ = "messages"

    id = db.Column(db.Integer, primary_key=True)
    conversation_id = db.Column(db.Integer, db.ForeignKey("conversations.id"), nullable=False)
    role = db.Column(db.String(16), nullable=False)            # user / assistant
    content_type = db.Column(db.String(16), default="text")    # text / image
    content = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            "id": self.id,
            "conversation_id": self.conversation_id,
            "role": self.role,
            "content_type": self.content_type,
            "content": self.content,
        }
