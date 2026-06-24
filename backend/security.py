"""鉴权工具：基于 itsdangerous 签发/校验 token。

为什么不用 flask-login 的 session？因为我们是【前后端分离】：
session 依赖 cookie，跨域（前端 5500 / 后端 5000）要处理 SameSite 很麻烦。
改成「登录发 token -> 前端存 localStorage -> 每次请求带 Authorization: Bearer」，
跨域零负担。
itsdangerous 是 Flask 自带依赖，无需额外安装。
"""
from functools import wraps
from flask import request, g, current_app
from itsdangerous import URLSafeTimedSerializer, BadSignature, SignatureExpired

from models import User


def _serializer():
    # 用 Flask 的 SECRET_KEY 作为签名密钥，salt 隔离不同用途的 token
    return URLSafeTimedSerializer(current_app.config["SECRET_KEY"], salt="agent-platform")


def issue_token(user_id):
    """登录成功后调用：把 user_id 签名成不可伪造的 token"""
    return _serializer().dumps({"uid": user_id})


def decode_token(token):
    """从 token 还原 user_id；无效或过期(7天)返回 None"""
    try:
        data = _serializer().loads(token, max_age=7 * 24 * 3600)
        return data.get("uid")
    except (BadSignature, SignatureExpired):
        return None


def login_required(f):
    """装饰器：校验请求头里的 token，通过则把当前用户挂到 g.current_user"""
    @wraps(f)
    def wrapper(*args, **kwargs):
        auth = request.headers.get("Authorization", "")
        if not auth.startswith("Bearer "):
            return {"error": "未登录"}, 401
        uid = decode_token(auth[7:])
        if uid is None:
            return {"error": "token 无效或已过期"}, 401
        user = User.query.get(uid)
        if user is None:
            return {"error": "用户不存在"}, 401
        g.current_user = user
        return f(*args, **kwargs)
    return wrapper
