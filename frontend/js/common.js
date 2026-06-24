/* ============================================================
   全局配置与通用工具（每个页面都引入）
   涵盖：jQuery 的 Ajax 封装、localStorage、DOM 动态创建(toast)
   ============================================================ */

// Flask 后端地址（开发期前端 5500 -> 后端 5000，靠 CORS 跨域）
const API_BASE = "http://127.0.0.1:5000";

// ---- 登录态：用 localStorage 存 token（对应"前后端分离 + Bearer token"方案）----
function getToken() { return localStorage.getItem("token"); }
function setToken(t) { localStorage.setItem("token", t); }
function clearToken() { localStorage.removeItem("token"); }
function getUsername() { return localStorage.getItem("username") || ""; }
function setUsername(n) { localStorage.setItem("username", n); }

// ---- 登录态守卫 ----
function requireAuth() {
  if (!getToken()) { location.href = "index.html"; }
}
function redirectIfAuthed() {
  if (getToken()) { location.href = "square.html"; }
}

// ---- 统一 Ajax 封装（jQuery $.ajax）：自动带 token，401 自动跳登录 ----
function api(method, path, data) {
  return $.ajax({
    url: API_BASE + path,
    method: method,
    contentType: "application/json",
    data: method === "GET" ? undefined : JSON.stringify(data || {}),
    headers: getToken() ? { Authorization: "Bearer " + getToken() } : {},
  }).fail(function (xhr) {
    if (xhr.status === 401) {       // token 失效 -> 回登录页
      clearToken();
      location.href = "index.html";
    }
  });
}

// ---- 从 URL 查询参数取值（chat 页取 agent_id 用）----
function getQueryParam(name) {
  return new URLSearchParams(location.search).get(name);
}

// ---- 轻量 toast（DOM 动态创建 + jQuery animate 淡入淡出）----
function toast(msg) {
  const el = $("<div class='toast'></div>").text(msg);
  $("#toast-container").append(el);
  el.animate({ opacity: 1 }, 200);
  setTimeout(() => el.fadeOut(300, () => el.remove()), 2000);
}

// ---- HTML 转义：把用户输入安全地显示到页面（防 XSS）----
function escapeHtml(s) {
  return $("<div/>").text(s == null ? "" : String(s)).html();
}

// ---- 取名字首字作为头像文字 ----
function initialOf(name) { return (name || "?").trim().charAt(0).toUpperCase(); }

// ---- 退出登录 ----
function logout() {
  clearToken();
  location.href = "index.html";
}
