# AI 智能体平台（迷你ChatGPT）

《移动互联原理与开发技术》期末大作业 —— 基于 Flask 的**前后端分离** Web 应用。
做一个迷你版"ChatGPT"：内置默认智能体、可自建智能体（基于系统提示词）、在线对话、文件分析、文生图与图生图。

> 主链路已全部打通：注册登录 → 智能体广场 / 新建智能体 → 对话（文字 / 文件分析 / 文生图 / 图生图）→ 会话历史。

---

## 一、功能

| 模块 | 说明 |
|---|---|
| 用户系统 | 注册 / 登录（密码哈希存储 + token 鉴权） |
| 智能体广场 | 展示内置默认智能体 + 当前用户自建的智能体 |
| 新建智能体 | 填名称、简介、头像色、**系统提示词**（决定智能体的人设与能力） |
| 对话页 | ChatGPT 风格：顶部模型切换、左侧会话历史栏、底部居中圆角输入框 |
| 会话历史 | 左侧栏列出历史会话，点击回看；支持新建 / 删除 |

### 对话能力矩阵（顶部可切换模型）

| 模型 | 📎 上传 | 行为 |
|---|---|---|
| `deepseek-v4-flash` | 文档（PDF / Word / txt） | 后端提取文本 → AI 分析 |
| `deepseek-v4-flash` | 无 | 多轮文字对话 |
| `auto-image` | 图片 | **图生图**（基于参考图 + 描述生成新图）|
| `auto-image` | 无 | 文生图（文字描述 → 图片）|

> 前端按模型动态限制上传类型：`deepseek-v4-flash` 模式只让选文档，`auto-image` 模式只让选图片。

---

## 二、技术栈

- **后端**：Flask 2.3 + Flask-SQLAlchemy + Flask-Cors + itsdangerous + pypdf + python-docx + SQLite
- **前端**：原生 HTML + 外部 CSS + JavaScript + **jQuery**（用于 Ajax 与 DOM 操作）
- **大模型**：中转站 `api.zhangsan.cool`（Anthropic Messages 兼容格式）

---

## 三、目录结构

```
ChatAgent/
├── backend/                  # Flask 后端（纯 API）
│   ├── app.py                # 入口：创建 app、注册蓝图、建表、内置默认智能体
│   ├── config.py             # 从 .env 读配置
│   ├── extensions.py         # db / cors 实例（避免循环导入）
│   ├── models.py             # 4 张表：User / Agent / Conversation / Message
│   ├── security.py           # token 签发/校验 + @login_required 装饰器
│   ├── requirements.txt
│   ├── .env.example          # 配置模板（复制为 .env 再填值）
│   ├── routes/
│   │   ├── auth.py           # 注册 / 登录 / 当前用户
│   │   ├── agents.py         # 智能体 列表 / 新建 / 详情
│   │   ├── chat.py           # 对话（文字 / 文生图 / 图生图 / 文件分析）
│   │   └── conversations.py  # 会话历史 列表 / 详情 / 删除
│   └── services/
│       └── llm_client.py     # 封装中转站调用（chat + generate_image 文生图/图生图）
├── frontend/                 # 静态前端（HTML + 外部CSS + jQuery）
│   ├── index.html            # 登录 / 注册
│   ├── square.html           # 智能体广场
│   ├── agent-new.html        # 新建智能体
│   ├── chat.html             # 对话页（ChatGPT 风格）
│   ├── css/style.css         # 外部样式表
│   └── js/                   # common / auth / square / agent-new / chat
└── README.md
```

---

## 四、启动方式

### 4.1 后端

```bash
cd backend
python -m venv venv
venv\Scripts\activate            # Windows；macOS/Linux: source venv/bin/activate
pip install -r requirements.txt
copy .env.example .env           # Windows；macOS/Linux: cp .env.example .env
# 编辑 .env 填入你自己的中转站 token
python app.py                    # http://127.0.0.1:5000
```

首次启动自动建表并写入内置「通用助手」默认智能体。

### 4.2 前端

推荐 VSCode 的 **Live Server**：打开 `frontend/`，右键 `index.html` → Open with Live Server（默认 5500）。
也可直接双击 `index.html`。前端通过 AJAX 跨域访问后端 5000 端口（后端已开 CORS）。

---

## 五、API 接口

| 方法 | 路径 | 说明 | 鉴权 |
|---|---|---|---|
| POST | `/api/auth/register` | 注册 `{username, password}` | 否 |
| POST | `/api/auth/login` | 登录，返回 token | 否 |
| GET | `/api/auth/me` | 当前用户 | 是 |
| GET | `/api/agents/` | 智能体列表（默认 + 自建） | 是 |
| POST | `/api/agents/` | 新建智能体 | 是 |
| GET | `/api/agents/<id>` | 智能体详情 | 是 |
| POST | `/api/chat/` | 对话：JSON（文字/画图）或 multipart（带文件/图片） | 是 |
| GET | `/api/conversations/?agent_id=` | 会话历史列表 | 是 |
| GET | `/api/conversations/<id>` | 会话详情（含全部消息） | 是 |
| DELETE | `/api/conversations/<id>` | 删除会话 | 是 |

`/api/chat/` 请求体：
- 无附件：`{agent_id, message, mode:"text"|"image", conversation_id?}`
- 带文件：`multipart/form-data`，字段 `agent_id, message, mode, file`
- 返回：`{conversation_id, title, reply_type:"text"|"image", reply}`

---

## 六、数据库设计（ER）

```
User ─┬─ 1:n ── Agent (owner_id；默认智能体 owner 为空)
      └─ 1:n ── Conversation ── 1:n ── Message
                Conversation 同时关联 Agent (agent_id)
```

- `User`：id, username, password_hash, created_at
- `Agent`：id, name, description, avatar_color, **system_prompt**, is_default, owner_id, created_at
- `Conversation`：id, user_id, agent_id, title, created_at
- `Message`：id, conversation_id, role(user/assistant), content_type(text/image), content, created_at

---

## 七、大模型调用说明（中转站）

中转站走 **Anthropic Messages 兼容格式**：`POST {BASE_URL}/v1/messages`，鉴权头 `Authorization: Bearer <token>`。

- **文字对话**：`model = deepseek-v4-flash`，智能体 `system_prompt` 填入请求的 `system` 字段，支持多轮上下文。
- **文件分析**：后端用 `pypdf`(PDF) / `python-docx`(Word) 提取文本，拼进消息发给 `deepseek-v4-flash`。
- **文生图**：`model = auto-image`，返回 markdown `![image](URL)`，后端正则提取图片 URL 交给前端 `<img>`。
- **图生图**：`model = auto-image`，请求体 `content` 含参考图 `{type:image, source:{type:base64, media_type, data}}` + 文字描述，生成新图。

> 实测：`/v1/images/generations` 在中转站返回 403，故文生图/图生图均走 `/v1/messages` 端点。
> 注：当前 key 的 `deepseek-v4-flash` 不具备视觉能力（图片输入会被拒），因此图片只走 `auto-image` 的图生图。

---

## 八、已知问题与后续

- 文件分析支持 PDF / Word(docx) / txt / md / csv / json 等；`.doc` 老格式暂不支持（python-docx 限制）。
- 图片仅用于 `auto-image` 图生图；`deepseek-v4-flash` 无视觉能力，不做图片理解。
- 后续可扩展：skill 模块、auto-image 一键生成智能体头像、流式输出、Docker 部署等。

---

## 九、安全注意事项

- `.env`、`venv/`、`*.db`、`instance/`、`*.docx`、`settings.json` 均在 `.gitignore`，**不会**进入版本库。
- **公开仓库前**：把 `.env` 里的 `LLM_AUTH_TOKEN` 换成占位符 `sk-xxx`。
- 密码以哈希存储（`werkzeug.security`），不存明文；用户输入在前端用 `.text()` / `escapeHtml` 转义，防 XSS。
