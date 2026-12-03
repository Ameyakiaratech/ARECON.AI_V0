/* Arecon Tender Analysis - API client, session and toast helpers.
   Talks only to the public API under /api/v1 on the same origin. */
(function () {
  "use strict";

  var TOKEN_KEY = "arecon.session";
  var API = "/api/v1";

  function getToken() {
    try { return sessionStorage.getItem(TOKEN_KEY); } catch (e) { return null; }
  }
  function setToken(token) {
    try { sessionStorage.setItem(TOKEN_KEY, token); } catch (e) { /* storage blocked */ }
  }
  function clearToken() {
    try { sessionStorage.removeItem(TOKEN_KEY); } catch (e) { /* storage blocked */ }
  }

  /* Decodes the JWT payload for display only. Authorisation is enforced by the API. */
  function claims(token) {
    try {
      var part = token.split(".")[1].replace(/-/g, "+").replace(/_/g, "/");
      while (part.length % 4) part += "=";
      return JSON.parse(atob(part));
    } catch (e) {
      return null;
    }
  }

  function ApiError(message, status, code) {
    this.message = message;
    this.status = status;
    this.code = code;
  }
  ApiError.prototype = Object.create(Error.prototype);

  async function errorFrom(response) {
    var message = response.status >= 500 || response.status === 404 || response.status === 405
      ? "The analysis service is not available on this server. Start the full application to continue."
      : "Request failed (" + response.status + ")";
    var code = "http_" + response.status;
    try {
      var body = await response.json();
      if (body && body.error) {
        message = body.error.message || message;
        code = body.error.code || code;
      }
    } catch (e) { /* not JSON */ }
    return new ApiError(message, response.status, code);
  }

  /* Core request. opts: method, json, form (FormData), raw (return Response), auth (default true). */
  async function request(path, opts) {
    opts = opts || {};
    var headers = {};
    var token = getToken();
    if (token && opts.auth !== false) headers.Authorization = "Bearer " + token;
    var init = { method: opts.method || "GET", headers: headers };
    if (opts.form) {
      init.body = opts.form;
    } else if (opts.body !== undefined) {
      headers["Content-Type"] = "application/json";
      init.body = JSON.stringify(opts.body);
    }
    var response;
    try {
      response = await fetch(API + path, init);
    } catch (e) {
      throw new ApiError("Cannot reach the server. Check your connection and try again.", 0, "network");
    }
    if (response.status === 401 && opts.auth !== false) {
      clearToken();
      if (!/login\.html$/.test(window.location.pathname)) {
        window.location.replace("/login.html?expired=1");
      }
      throw new ApiError("Your session has expired. Sign in again.", 401, "unauthorized");
    }
    if (!response.ok) throw await errorFrom(response);
    if (opts.raw) return response;
    if (response.status === 204) return null;
    return response.json();
  }

  async function login(username, password) {
    var form = new URLSearchParams();
    form.set("username", username);
    form.set("password", password);
    var response;
    try {
      response = await fetch(API + "/auth/login", {
        method: "POST",
        headers: { "Content-Type": "application/x-www-form-urlencoded" },
        body: form.toString()
      });
    } catch (e) {
      throw new ApiError("Cannot reach the server. Check your connection and try again.", 0, "network");
    }
    if (!response.ok) throw await errorFrom(response);
    var data = await response.json();
    setToken(data.access_token);
    return claims(data.access_token);
  }

  /* Toasts: short, non-blocking feedback in the bottom-right corner. */
  function toast(message, kind) {
    var wrap = document.getElementById("toastWrap");
    if (!wrap) {
      wrap = document.createElement("div");
      wrap.id = "toastWrap";
      wrap.className = "toast-wrap";
      wrap.setAttribute("role", "status");
      wrap.setAttribute("aria-live", "polite");
      document.body.appendChild(wrap);
    }
    var node = document.createElement("div");
    node.className = "toast" + (kind === "error" ? " toast--error" : kind === "ok" ? " toast--ok" : "");
    node.textContent = message;
    wrap.appendChild(node);
    setTimeout(function () {
      node.style.transition = "opacity .3s";
      node.style.opacity = "0";
      setTimeout(function () { node.remove(); }, 320);
    }, 4200);
  }

  function formatDate(value) {
    if (!value) return "";
    var date = new Date(value);
    if (isNaN(date.getTime())) return "";
    return date.toLocaleString("en-GB", { day: "2-digit", month: "short", year: "numeric", hour: "2-digit", minute: "2-digit" });
  }

  function escapeHtml(value) {
    return String(value === null || value === undefined ? "" : value)
      .replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;").replace(/'/g, "&#39;");
  }

  window.Arecon = {
    api: { request: request, login: login, ApiError: ApiError },
    session: { getToken: getToken, setToken: setToken, clearToken: clearToken, claims: claims },
    toast: toast,
    formatDate: formatDate,
    escapeHtml: escapeHtml
  };
})();
