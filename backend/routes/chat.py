"""对话路由：文字聊天 / 文生图 / 图生图 / 文件上传分析。

上传按类型分流（前端按模型限制可选类型）：
    图片 -> auto-image 图生图（基于参考图 + 文字描述生成新图）
    文档(PDF/Word/txt) -> 提取文本 -> deepseek-v4-flash 分析
"""
import io
import base64
from flask import Blueprint, request, g

from extensions import db
from models import Agent, Conversation, Message
from security import login_required
from services.llm_client import chat as llm_chat, generate_image, LLMError

bp = Blueprint("chat", __name__, url_prefix="/api/chat")

MAX_FILE_BYTES = 5 * 1024 * 1024  # 5MB


def _extract_text(filename, data_bytes):
    """从上传文件提取纯文本。返回 (文本, 错误信息)；成功时错误信息为 None。"""
    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    try:
        if ext in ("txt", "md", "csv", "json", "log", "py", "js", "html", "css", "xml"):
            return data_bytes.decode("utf-8", errors="ignore"), None
        if ext == "pdf":
            from pypdf import PdfReader
            reader = PdfReader(io.BytesIO(data_bytes))
            text = "\n".join((p.extract_text() or "") for p in reader.pages)
            return text, None
        if ext == "docx":
            import docx
            doc = docx.Document(io.BytesIO(data_bytes))
            return "\n".join(p.text for p in doc.paragraphs), None
        return None, "暂不支持该文件类型（支持 txt/md/csv/json/pdf/docx 等）"
    except Exception as e:
        return None, f"文件解析失败: {e}"


def _ensure_conversation(user_id, agent_id, conversation_id, first_message=None):
    """有 conversation_id 就复用，否则新建一个会话（标题取首条消息前若干字）"""
    if conversation_id:
        conv = Conversation.query.get(conversation_id)
        if not conv or conv.user_id != user_id:
            return None
        return conv
    title = ((first_message or "新对话").strip()[:20]) or "新对话"
    conv = Conversation(user_id=user_id, agent_id=agent_id, title=title)
    db.session.add(conv)
    db.session.flush()
    return conv


@bp.post("/")
@login_required
def send():
    # 同时兼容 JSON（无文件）与 multipart（带文件）
    has_file = bool(request.files)
    if has_file:
        text = (request.form.get("message") or "").strip()
        agent_id = request.form.get("agent_id", type=int)
        conversation_id = request.form.get("conversation_id", type=int)
        mode = request.form.get("mode", "text")
        upload = request.files.get("file")
    else:
        data = request.get_json() or {}
        text = (data.get("message") or "").strip()
        agent_id = data.get("agent_id")
        conversation_id = data.get("conversation_id")
        mode = data.get("mode", "text")
        upload = None

    if not agent_id:
        return {"error": "缺少 agent_id"}, 400
    agent = Agent.query.get(agent_id)
    if not agent:
        return {"error": "智能体不存在"}, 404

    upload_name = upload.filename if (upload and upload.filename) else ""
    upload_mime = (upload.mimetype or "") if upload else ""

    # ============ A) 上传图片 -> auto-image 图生图 ============
    if upload and upload_name and upload_mime.startswith("image/"):
        raw = upload.read()
        if len(raw) > MAX_FILE_BYTES:
            return {"error": "文件过大（限 5MB）"}, 400
        store_user = (text + " " if text else "") + "📎" + upload_name
        conv = _ensure_conversation(g.current_user.id, agent_id, conversation_id, store_user)
        if conv is None:
            return {"error": "会话不存在"}, 404
        try:
            b64 = base64.b64encode(raw).decode("ascii")
            image_src = generate_image(
                text or "请基于这张图片生成一张新图。",
                image_b64=b64, mime=upload_mime,
            )
        except LLMError as e:
            db.session.rollback()
            return {"error": f"图片生成失败: {e}"}, 502
        db.session.add(Message(conversation_id=conv.id, role="user",
                               content_type="text", content=store_user))
        db.session.add(Message(conversation_id=conv.id, role="assistant",
                               content_type="image", content=image_src))
        db.session.commit()
        return {"conversation_id": conv.id, "title": conv.title,
                "reply_type": "image", "reply": image_src}

    # ============ B) 上传文档 -> 提取文本拼进消息 ============
    file_label = ""
    full_text = text
    if upload and upload_name:   # 走到这里说明是非图片文件
        raw = upload.read()
        if len(raw) > MAX_FILE_BYTES:
            return {"error": "文件过大（限 5MB）"}, 400
        file_text, err = _extract_text(upload_name, raw)
        if err:
            return {"error": err}, 400
        file_label = upload_name
        full_text = (text + "\n\n" if text else "") + \
                    "（以下是上传文件 " + file_label + " 的内容，请据此回答）\n" + (file_text or "")

    # 存库用的用户消息：原始输入 + 📎文件名（不存全文）
    store_user = text
    if file_label:
        store_user = (text + " " if text else "") + "📎" + file_label

    seed = store_user or file_label or "新对话"
    conv = _ensure_conversation(g.current_user.id, agent_id, conversation_id, seed)
    if conv is None:
        return {"error": "会话不存在"}, 404
    if not full_text:
        return {"error": "消息不能为空"}, 400

    try:
        if mode == "image":
            # ---- 文生图（无参考图）----
            image_src = generate_image(full_text)
            db.session.add(Message(conversation_id=conv.id, role="user",
                                   content_type="text", content=full_text))
            db.session.add(Message(conversation_id=conv.id, role="assistant",
                                   content_type="image", content=image_src))
            db.session.commit()
            return {"conversation_id": conv.id, "title": conv.title,
                    "reply_type": "image", "reply": image_src}

        # ---- 文字对话：历史 + 当前（可能含文件内容）----
        history = (Message.query
                   .filter_by(conversation_id=conv.id)
                   .order_by(Message.created_at.asc()).all())
        messages = [
            {"role": m.role, "content": m.content}
            for m in history if m.content_type == "text"
        ]
        messages.append({"role": "user", "content": full_text})

        reply = llm_chat(messages, system_prompt=agent.system_prompt)

        db.session.add(Message(conversation_id=conv.id, role="user",
                               content_type="text", content=store_user))
        db.session.add(Message(conversation_id=conv.id, role="assistant",
                               content_type="text", content=reply))
        db.session.commit()
        return {"conversation_id": conv.id, "title": conv.title,
                "reply_type": "text", "reply": reply}

    except LLMError as e:
        db.session.rollback()
        return {"error": f"模型调用失败: {e}"}, 502
