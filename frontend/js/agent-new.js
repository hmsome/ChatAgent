/* 新建智能体：收集表单 -> POST /api/agents/ -> 跳回广场 */
$(function () {
  requireAuth();
  $("#btn-cancel").click(() => (location.href = "square.html"));

  $("#btn-submit").click(function () {
    const data = {
      name: $("#name").val().trim(),
      description: $("#description").val().trim(),
      avatar_color: $("#avatar_color").val(),
      system_prompt: $("#system_prompt").val().trim(),
    };
    if (!data.name) { toast("请填写名称"); return; }

    const $btn = $(this).prop("disabled", true).text("创建中...");
    api("POST", "/api/agents/", data)
      .done(function () {
        toast("创建成功");
        setTimeout(() => (location.href = "square.html"), 600);
      })
      .fail(function (xhr) {
        toast((xhr.responseJSON && xhr.responseJSON.error) || "创建失败");
        $btn.prop("disabled", false).text("创建");
      });
  });
});
