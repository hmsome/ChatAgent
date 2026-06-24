/* 对话页（ChatGPT 风格）：模型切换 + 会话历史 + 文件/图片上传 + 统一发送
   上传类型随模型切换：
     deepseek-v4-flash -> 文档(PDF/Word/txt)，提取文本分析
     auto-image        -> 图片，图生图（基于参考图 + 描述生成新图）        */
$(function () {
  requireAuth();
  const agentId = getQueryParam("agent_id");
  if (!agentId) { location.href = "square.html"; return; }

  let conversationId = null;
  let mode = "text";
  let sending = false;
  let pendingFile = null;

  const ACCEPT_TEXT  = ".pdf,.docx,.txt,.md,.csv,.json,.log,.py,.js,.html,.xml";
  const ACCEPT_IMAGE = "image/png,image/jpeg,image/webp,image/gif";

  // ---- 1) 智能体信息 ----
  api("GET", "/api/agents/" + agentId).done(function (a) {
    $("#agent-dot").css("background", a.avatar_color);
    $("#agent-name").text(a.name);
    $("#welcome-title").text("和「" + a.name + "」开始对话");
  });

  // ---- 2) 会话历史列表 ----
  function loadConvList(activeId) {
    api("GET", "/api/conversations/?agent_id=" + agentId).done(function (list) {
      const $list = $("#conv-list").empty();
      if (!list.length) { $list.append('<div class="conv-empty muted">暂无历史对话</div>'); return; }
      list.forEach(function (c) {
        const $item = $('<div class="conv-item"></div>').text(c.title || "新对话");
        if (c.id === Number(activeId)) $item.addClass("active");
        $item.click(function () { openConversation(c.id); });
        $list.append($item);
      });
    });
  }
  loadConvList(null);

  function openConversation(cid) {
    api("GET", "/api/conversations/" + cid).done(function (res) {
      conversationId = cid;
      $("#msg-stream").empty();
      $("#chat-welcome").hide();
      res.messages.forEach(function (m) {
        if (m.role === "user") addBubble("user", m.content, "text");
        else addBubble("assistant", m.content, m.content_type);
      });
      loadConvList(cid);
      scrollBottom();
    });
  }

  $("#btn-new-chat").click(function () {
    conversationId = null;
    $("#msg-stream").empty();
    $("#chat-welcome").show();
    loadConvList(null);
    clearAttach();
    $("#input").focus();
  });

  // ---- 3) 模型切换：动态限制上传类型 + 占位符 ----
  function applyMode(newMode) {
    mode = newMode;
    $("#file-input").attr("accept", mode === "image" ? ACCEPT_IMAGE : ACCEPT_TEXT);
    clearAttach();   // 切换模型时清空已选附件，避免类型错配
    $("#input").attr("placeholder",
      mode === "image" ? "描述如何生成图片，或上传图片做图生图..."
                       : "给智能体发消息，或上传文件（PDF/Word/txt）分析...");
  }
  $("#model-btn").click(function (e) { e.stopPropagation(); $("#model-menu").toggleClass("show"); });
  $("#model-menu").click(function (e) { e.stopPropagation(); });
  $(document).click(function () { $("#model-menu").removeClass("show"); });
  $(".model-option").click(function () {
    const $opt = $(this);
    $(".model-option").removeClass("selected");
    $opt.addClass("selected");
    $("#model-label").text($opt.find(".mo-name").text());
    applyMode($opt.data("mode"));
    $("#model-menu").removeClass("show");
  });
  applyMode("text");   // 初始：deepseek 文字模式

  // ---- 4) 消息气泡 ----
  function addBubble(role, content, type) {
    $("#chat-welcome").hide();
    const $bubble = $('<div class="msg-bubble"></div>');
    if (type === "image") {
      $bubble.append($("<img>").attr("src", content).attr("alt", "图片"));
    } else {
      $bubble.text(content);
    }
    const $row = $('<div class="msg-row"></div>').addClass(role).append($bubble);
    $("#msg-stream").append($row);
    $row.hide().fadeIn(180);
    scrollBottom();
    return $row;
  }
  function scrollBottom() {
    const $s = $("#chat-scroll");
    $s.stop().animate({ scrollTop: $s[0].scrollHeight }, 120);
  }

  // ---- 5) 文件/图片上传（类型由模型决定）----
  $("#btn-attach").click(function () { $("#file-input").click(); });
  $("#file-input").change(function () {
    const file = this.files[0];
    if (!file) return;
    if (file.size > 5 * 1024 * 1024) { toast("文件过大，限 5MB 以内"); this.value = ""; return; }
    pendingFile = file;
    const isImg = file.type.startsWith("image/");
    if (isImg) {
      const reader = new FileReader();
      reader.onload = function () {
        $("#attach-area").html(
          '<div class="attach-chip attach-img"><img class="attach-thumb"><span class="attach-name"></span>' +
          '<span class="attach-x" title="移除">×</span></div>');
        $("#attach-area .attach-thumb").attr("src", reader.result);
        $("#attach-area .attach-name").text(file.name);
        $("#attach-area .attach-x").click(clearAttach);
        updateSendBtn();
      };
      reader.readAsDataURL(file);
    } else {
      const sz = file.size;
      const sizeText = sz < 1024 ? (sz + "B")
                     : sz < 1048576 ? ((sz / 1024).toFixed(1) + "KB")
                                    : ((sz / 1048576).toFixed(1) + "MB");
      $("#attach-area").html(
        '<div class="attach-chip">📄 <span class="attach-name"></span>' +
        '<span class="attach-size"> (' + sizeText + ')</span>' +
        '<span class="attach-x" title="移除">×</span></div>');
      $("#attach-area .attach-name").text(file.name);
      $("#attach-area .attach-x").click(clearAttach);
      updateSendBtn();
    }
    this.value = "";
  });
  function clearAttach() {
    pendingFile = null;
    $("#attach-area").empty();
    updateSendBtn();
  }

  // ---- 6) 发送（有附件走 FormData，否则 JSON）----
  function send() {
    if (sending) return;
    const text = $("#input").val().trim();
    if (!text && !pendingFile) return;

    // 用户消息预览（图片附缩略图）
    addBubble("user", pendingFile ? ((text ? text + " " : "") + "📎 " + pendingFile.name) : text, "text");
    if (pendingFile && pendingFile.type.startsWith("image/")) {
      addBubble("user", URL.createObjectURL(pendingFile), "image");
    }
    $("#input").val("").height("auto");
    const fileToSend = pendingFile;
    clearAttach();
    sending = true;
    updateSendBtn();

    const isImg2Img = fileToSend && fileToSend.type.startsWith("image/");
    const $thinking = addBubble("assistant",
      (isImg2Img || mode === "image") ? "正在生成图片..." : "正在思考...", "text");
    const wasNew = !conversationId;

    let req;
    if (fileToSend) {
      const fd = new FormData();
      fd.append("agent_id", agentId);
      if (conversationId) fd.append("conversation_id", conversationId);
      fd.append("message", text);
      fd.append("mode", mode);
      fd.append("file", fileToSend);
      req = $.ajax({
        url: API_BASE + "/api/chat/", method: "POST", data: fd,
        processData: false, contentType: false,
        headers: { Authorization: "Bearer " + getToken() },
      }).fail(function (xhr) {
        if (xhr.status === 401) { clearToken(); location.href = "index.html"; }
      });
    } else {
      req = api("POST", "/api/chat/", {
        agent_id: Number(agentId), conversation_id: conversationId,
        message: text, mode: mode,
      });
    }

    req.done(function (res) {
      conversationId = res.conversation_id;
      $thinking.remove();
      addBubble("assistant", res.reply, res.reply_type);
      if (wasNew) loadConvList(res.conversation_id);
    }).fail(function (xhr) {
      $thinking.remove();
      toast((xhr.responseJSON && xhr.responseJSON.error) || "请求失败");
    }).always(function () {
      sending = false;
      updateSendBtn();
      $("#input").focus();
    });
  }

  function updateSendBtn() {
    const has = $("#input").val().trim() || pendingFile;
    $("#btn-send").prop("disabled", sending || !has);
  }

  $("#btn-send").click(send);
  $("#input")
    .on("input", function () {
      this.style.height = "auto";
      this.style.height = Math.min(this.scrollHeight, 200) + "px";
      updateSendBtn();
    })
    .keydown(function (e) {
      if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); send(); }
    });
});
