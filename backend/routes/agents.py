"""智能体路由：列表 / 新建 / 详情。

「新建智能体」的本质就是存一段 system_prompt —— 对应方案 A。
"""
from flask import Blueprint, request, g

from extensions import db
from models import Agent
from security import login_required

bp = Blueprint("agents", __name__, url_prefix="/api/agents")


@bp.get("/")
@login_required
def list_agents():
    """返回当前用户可见的智能体：内置默认 + 自己创建的"""
    uid = g.current_user.id
    q = Agent.query.filter(
        db.or_(Agent.is_default.is_(True), Agent.owner_id == uid)
    ).order_by(Agent.is_default.desc(), Agent.created_at.desc())
    return [a.to_dict() for a in q.all()]


@bp.post("/")
@login_required
def create_agent():
    data = request.get_json() or {}
    name = (data.get("name") or "").strip()
    if not name:
        return {"error": "智能体名称不能为空"}, 400

    agent = Agent(
        name=name,
        description=(data.get("description") or "").strip(),
        system_prompt=(data.get("system_prompt") or "").strip(),
        avatar_color=(data.get("avatar_color") or "#5b8def"),
        owner_id=g.current_user.id,
    )
    db.session.add(agent)
    db.session.commit()
    return agent.to_dict(), 201


@bp.get("/<int:agent_id>")
@login_required
def get_agent(agent_id):
    agent = Agent.query.get_or_404(agent_id)
    return agent.to_dict()
