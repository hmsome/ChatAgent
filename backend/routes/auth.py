"""认证路由：注册 / 登录 / 获取当前用户。"""
from flask import Blueprint, request, g

from extensions import db
from models import User
from security import issue_token, login_required

bp = Blueprint("auth", __name__, url_prefix="/api/auth")


@bp.post("/register")
def register():
    data = request.get_json() or {}
    username = (data.get("username") or "").strip()
    password = data.get("password") or ""

    if not username or not password:
        return {"error": "用户名和密码不能为空"}, 400
    if len(password) < 6:
        return {"error": "密码至少 6 位"}, 400
    if User.query.filter_by(username=username).first():
        return {"error": "用户名已存在"}, 409

    user = User(username=username)
    user.set_password(password)  # 只存哈希
    db.session.add(user)
    db.session.commit()

    return {"token": issue_token(user.id), "user": user.to_dict()}, 201


@bp.post("/login")
def login():
    data = request.get_json() or {}
    username = (data.get("username") or "").strip()
    password = data.get("password") or ""

    user = User.query.filter_by(username=username).first()
    if not user or not user.check_password(password):
        return {"error": "用户名或密码错误"}, 401

    return {"token": issue_token(user.id), "user": user.to_dict()}


@bp.get("/me")
@login_required
def me():
    return g.current_user.to_dict()
