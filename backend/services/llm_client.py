"""大模型调用封装。

中转站走【Anthropic Messages 兼容格式】（即 Claude Code 用的格式）：
    POST {BASE_URL}/v1/messages
    请求体: { model, system, messages:[{role, content}], max_tokens }
    鉴权头: Authorization: Bearer <token>

两个能力：
    chat()         -> deepseek-v4-flash，文字对话
    generate_image() -> auto-image(gpt-image-2)，文生图
                       （Anthropic 原生无文生图，这里用 OpenAI /v1/images/generations
                         兼容格式尝试，待用 curl 实测中转站后最终确认。）
"""
import re
import requests
from config import Config


class LLMError(Exception):
    """把网络/接口错误统一包成业务异常，路由层捕获后返回 502"""
    pass


def _headers():
    return {
        "Authorization": f"Bearer {Config.LLM_AUTH_TOKEN}",
        "content-type": "application/json",
        # Anthropic 格式要求的版本头（中转站一般也会校验）
        "anthropic-version": "2023-06-01",
    }


def _post(url, payload, timeout=60):
    try:
        resp = requests.post(url, headers=_headers(), json=payload, timeout=timeout)
    except requests.RequestException as e:
        raise LLMError(f"网络请求失败: {e}")
    if resp.status_code >= 400:
        # 截断过长的错误体，避免日志爆炸
        raise LLMError(f"接口返回 {resp.status_code}: {resp.text[:300]}")
    return resp.json()


def chat(messages, system_prompt=""):
    """文字对话。

    messages: [{"role":"user"|"assistant","content":"..."}, ...]
    system_prompt: 智能体的系统提示词（就是「新建智能体」时填的那段）
    返回: 助手回复的纯文本
    """
    payload = {
        "model": Config.LLM_CHAT_MODEL,
        "max_tokens": 1024,
        "messages": messages,
    }
    if system_prompt:
        payload["system"] = system_prompt

    data = _post(f"{Config.LLM_BASE_URL}/v1/messages", payload, timeout=60)

    # Anthropic 响应: {"content":[{"type":"text","text":"..."}], ...}
    blocks = data.get("content", [])
    text = "".join(b.get("text", "") for b in blocks if b.get("type") == "text")
    if not text:
        # 极少数情况：返回结构异常，把原始响应吐出来便于排查
        raise LLMError(f"未解析到回复文本，原始响应: {str(data)[:300]}")
    return text


def generate_image(prompt, image_b64=None, mime="image/png"):
    """文生图 / 图生图。

    实测结论：auto-image 走【/v1/messages 端点】，返回 markdown 图片语法 ![image](URL)，
    从中提取图片 URL 供前端 <img> 显示。
    传入 image_b64 时为【图生图】（基于参考图生成新图）；否则为普通文生图。
    """
    if image_b64:
        content = [
            {"type": "text", "text": prompt or "请基于这张图片生成一张新图。"},
            {"type": "image", "source": {"type": "base64", "media_type": mime, "data": image_b64}},
        ]
    else:
        content = prompt
    payload = {
        "model": Config.LLM_IMAGE_MODEL,
        "max_tokens": 1024,
        "messages": [{"role": "user", "content": content}],
    }
    data = _post(f"{Config.LLM_BASE_URL}/v1/messages", payload, timeout=120)

    blocks = data.get("content", [])
    text = "".join(b.get("text", "") for b in blocks if b.get("type") == "text")
    if not text:
        raise LLMError(f"未解析到回复文本，原始响应: {str(data)[:300]}")

    # 1) 优先匹配 markdown 图片语法 ![...](url)
    m = re.search(r"!\[[^\]]*\]\((https?://[^\s)]+)\)", text)
    if m:
        return m.group(1)
    # 2) 兜底：直接找图片直链
    m = re.search(r"(https?://[^\s)\"']+\.(?:png|jpe?g|webp|gif))", text, re.I)
    if m:
        return m.group(1)
    raise LLMError(f"未从回复中解析到图片 URL，原始文本: {text[:200]}")
