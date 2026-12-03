/* Sign-in page: posts credentials to the API, stores the session token and opens the workspace. */
(function () {
  "use strict";

  var A = window.Arecon;
  var form = document.getElementById("loginForm");
  var notice = document.getElementById("loginNotice");
  var button = document.getElementById("loginButton");

  function show(message, kind) {
    notice.textContent = message;
    notice.className = "notice notice--" + (kind || "error");
  }

  if (A.session.getToken() && A.session.claims(A.session.getToken())) {
    window.location.replace("/app.html");
    return;
  }

  if (new URLSearchParams(window.location.search).get("expired") === "1") {
    show("Your session has expired. Please sign in again.", "info");
  }

  form.addEventListener("submit", async function (event) {
    event.preventDefault();
    var username = form.username.value.trim();
    var password = form.password.value;
    if (username.length < 3 || !password) {
      show("Enter your username and password.", "error");
      return;
    }
    button.disabled = true;
    button.textContent = "Signing in...";
    try {
      await A.api.login(username, password);
      window.location.replace("/app.html");
    } catch (error) {
      show(error.message || "Sign-in failed.", "error");
      button.disabled = false;
      button.textContent = "Sign in";
    }
  });
})();
