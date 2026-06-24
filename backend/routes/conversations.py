"""会话历史路由：列表 / 详情(含消息) / 删除。

用于对话页左侧的「历史记录」栏（模仿 ChatGPT 的会话列表）。
"""
from flask import Blueprint, request, g

from extensions import db
from models import Conversation, Message, Agent
from security import login_required

bp = Blueprint("conversations", __name__, url_prefix="/api/conversations")


@bp.get("/")
@login_required
def list_my():
    """当前用户的会话列表，按时间倒序。可用 ?agent_id= 过滤某个智能体下的会话。"""
    uid = g.current_user.id
    q = Conversation.query.filter_by(user_id=uid)
    agent_id = request.args.get("agent_id", type=int)
    if agent_id:
        q = q.filter_by(agent_id=agent_id)
    convs = q.order_by(Conversation.created_at.desc()).all()

    # 带上智能体名，方便前端展示
    agent_map = {a.id: a.name for a in Agent.query.all()}
    result = []
    for c in convs:
        d = c.to_dict()
        d["agent_name"] = agent_map.get(c.agent_id, "")
        result.append(d)
    return result


@bp.get("/<int:cid>")
@login_required
def detail(cid):
    """某个会话的全部消息（用于点击历史会话时回看内容）"""
    conv = Conversation.query.get_or_404(cid)
    if conv.user_id != g.current_user.id:
        return {"error": "无权访问"}, 403
    msgs = (Message.query
            .filter_by(conversation_id=cid)
            .order_by(Message.created_at.asc()).all())
    return {
        "conversation": conv.to_dict(),
        "messages": [m.to_dict() for m in msgs],
    }


@bp.delete("/<int:cid>")
@login_required
def delete(cid):
    conv = Conversation.query.get_or_404(cid)
    if conv.user_id != g.current_user.id:
        return {"error": "无权访问"}, 403
    Message.query.filter_by(conversation_id=cid).delete()  # 先删消息再删会话
    db.session.delete(conv)
    db.session.commit()
    return {"ok": True}
