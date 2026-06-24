/* 登录/注册页逻辑 */
$(function () {
  redirectIfAuthed(); // 已登录直接进广场

  function submit(isRegister) {
    const username = $("#username").val().trim();
    const password = $("#password").val();
    const $tip = $("#auth-tip");

    if (!username || !password) {
      $tip.text("请输入用户名和密码").addClass("error");
      return;
    }
    $tip.text("");

    const path = isRegister ? "/api/auth/register" : "/api/auth/login";
    api("POST", path, { username, password })
      .done(function (res) {
        setToken(res.token);
        setUsername(res.user.username);
        location.href = "square.html";
      })
      .fail(function (xhr) {
        const msg = (xhr.responseJSON && xhr.responseJSON.error) || "请求失败，请检查后端是否启动";
        $tip.text(msg).addClass("error");
      });
  }

  $("#btn-login").click(() => submit(false));
  $("#btn-register").click(() => submit(true));
  // 回车键触发登录
  $("#password").keydown(function (e) {
    if (e.key === "Enter") submit(false);
  });
});
