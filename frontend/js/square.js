/* 智能体广场：列出智能体，jQuery 遍历 + 动态创建卡片 DOM */
$(function () {
  requireAuth();
  $("#nav-username").text("👤 " + getUsername());
  $("#btn-logout").click(logout);
  $("#btn-new").click(() => (location.href = "agent-new.html"));

  function render(list) {
    const $grid = $("#agent-grid").empty();
    if (!list.length) {
      $grid.append('<div class="empty">还没有智能体，点右上角新建一个吧</div>');
      return;
    }
    list.forEach(function (a) {
      const tag = a.is_default
        ? '<span class="tag">默认</span>'
        : '<span class="tag muted">自建</span>';
      // 用字符串拼卡片结构，用户输入部分用 escapeHtml 防注入
      const card = $(
        '<div class="agent-card">' +
        '  <div class="avatar" style="background:' + a.avatar_color + '">' + escapeHtml(initialOf(a.name)) + '</div>' +
        '  <div class="name">' + escapeHtml(a.name) + ' ' + tag + '</div>' +
        '  <div class="desc">' + escapeHtml(a.description || "暂无描述") + '</div>' +
        '  <button class="btn-block">开始对话</button>' +
        '</div>'
      );
      // 点击卡片按钮 -> 进对话页（带 agent_id）
      card.find("button").click(function () {
        location.href = "chat.html?agent_id=" + a.id;
      });
      $grid.append(card);
    });
  }

  api("GET", "/api/agents/").done(render).fail(function () {
    $("#agent-grid").html('<div class="empty">加载失败，请确认后端已启动</div>');
  });
});
