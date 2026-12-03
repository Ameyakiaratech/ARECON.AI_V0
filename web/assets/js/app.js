/* Arecon workspace: tenders, new analysis, review queue and tender detail.
   Every action calls the public API; the API enforces roles and ownership. */
(function () {
  "use strict";

  var A = window.Arecon;
  var esc = A.escapeHtml;
  var token = A.session.getToken();
  var me = token ? A.session.claims(token) : null;
  if (!me || !me.role) {
    window.location.replace("/login.html");
    return;
  }

  var view = document.getElementById("view");
  var pollTimer = null;
  var STAGES = [
    ["queued", "Queued"],
    ["parsing", "Parsing"],
    ["indexing", "Indexing"],
    ["generating_questions", "Questions"],
    ["answering", "Answering"],
    ["summarising", "Summaries"],
    ["review", "Ready for review"]
  ];
  var LABELS = {
    queued: "Queued", parsing: "Parsing", indexing: "Indexing", generating_questions: "Generating questions",
    answering: "Answering", summarising: "Writing summaries", review: "Ready for review",
    approved: "Approved", failed: "Failed"
  };
  var DONE_STATES = { review: 1, approved: 1, failed: 1 };
  var STATUS_PILL = {
    review: "pill--reviewed", approved: "pill--verified", failed: "pill--not_found"
  };

  /* ---------- Shell ----------------------------------------------------- */
  function setupShell() {
    document.getElementById("userName").textContent = me.sub;
    document.getElementById("userRole").textContent = me.role.charAt(0).toUpperCase() + me.role.slice(1);
    var buttons = document.querySelectorAll("#appNav button");
    buttons.forEach(function (button) {
      var roles = button.getAttribute("data-roles");
      if (roles && roles.split(",").indexOf(me.role) === -1) button.classList.add("hidden");
    });
    document.getElementById("signOut").addEventListener("click", function () {
      A.session.clearToken();
      window.location.replace("/login.html");
    });
    document.getElementById("appNav").addEventListener("click", function (event) {
      var button = event.target.closest("button[data-route]");
      if (!button) return;
      window.location.hash = "#/" + button.getAttribute("data-route");
    });
  }

  function markNav(route) {
    document.querySelectorAll("#appNav button").forEach(function (button) {
      button.setAttribute("aria-current", button.getAttribute("data-route") === route ? "page" : "false");
    });
  }

  function stopPolling() {
    if (pollTimer) clearInterval(pollTimer);
    pollTimer = null;
  }

  function startPolling(fn, ms) {
    stopPolling();
    pollTimer = setInterval(fn, ms);
  }

  function loading() {
    view.innerHTML =
      '<div class="empty"><div class="skeleton" style="width:240px;margin:0 auto 14px"></div>' +
      '<div class="skeleton" style="width:160px;margin:0 auto"></div></div>';
  }

  function errorView(error) {
    view.innerHTML =
      '<div class="notice notice--error" role="alert">' + esc(error.message || "Something went wrong.") + "</div>";
  }

  function statusPill(status) {
    var cls = STATUS_PILL[status] || "pill--progress";
    return '<span class="pill ' + cls + '">' + esc(LABELS[status] || status) + "</span>";
  }

  function answerPill(answer) {
    if (answer.status === "not_found") return '<span class="pill pill--not_found">Not found</span>';
    if (answer.reviewer_corrected || (answer.flagged && answer.reviewed_at)) {
      return '<span class="pill pill--reviewed">Reviewed</span>';
    }
    return '<span class="pill pill--verified">Verified</span>';
  }

  /* ---------- Tenders list ------------------------------------------------- */
  async function renderTenders(queueOnly) {
    loading();
    var tenders;
    try {
      tenders = await A.api.request("/tenders");
    } catch (error) {
      return errorView(error);
    }
    if (queueOnly) tenders = tenders.filter(function (t) { return t.status === "review"; });
    var title = queueOnly ? "Review queue" : "Tenders";
    var lead = queueOnly
      ? "Tenders that are ready for a reviewer's decision."
      : "Every tender you can access, with its current stage.";
    var rows = tenders.map(function (t) {
      return "<tr>" +
        '<td><a href="#/tender/' + esc(t.id) + '" style="color:var(--ink);font-weight:600">' + esc(t.name) + "</a>" +
        '<div class="small muted">' + esc(t.files.length) + " file(s)</div></td>" +
        "<td>" + statusPill(t.status) + '<div class="small muted" style="margin-top:6px">' + esc(t.progress_message) + "</div></td>" +
        '<td class="small muted">' + esc(t.created_by) + "</td>" +
        '<td class="small muted">' + esc(A.formatDate(t.updated_at)) + "</td>" +
        '<td class="num"><a class="btn btn--ghost btn--sm" href="#/tender/' + esc(t.id) + '">Open</a></td>' +
        "</tr>";
    }).join("");
    view.innerHTML =
      '<header class="app__head"><div><span class="eyebrow">Workspace</span><h1 style="margin-top:10px">' + title + "</h1>" +
      '<p class="muted" style="margin-top:6px">' + lead + "</p></div>" +
      (me.role !== "reviewer" ? '<a class="btn btn--primary" href="#/new">New analysis</a>' : "") + "</header>" +
      '<section class="panel">' + (tenders.length ? '<div class="table-wrap"><table class="table">' +
        "<thead><tr><th>Tender</th><th>Status</th><th>Owner</th><th>Updated</th><th></th></tr></thead>" +
        "<tbody>" + rows + "</tbody></table></div>" :
        '<div class="empty"><h3>' + (queueOnly ? "Nothing waiting for review" : "No tenders yet") + "</h3>" +
        '<p class="small">' + (queueOnly ? "Approved and in-progress tenders appear here when ready." :
          "Start your first analysis by uploading a tender pack.") + "</p>" +
        (me.role !== "reviewer" ? '<a class="btn btn--primary" href="#/new" style="margin-top:14px">New analysis</a>' : "") +
        "</div>") + "</section>";
    startPolling(function () {
      if (window.location.hash === (queueOnly ? "#/review" : "#/tenders") || window.location.hash === "") {
        renderTenders(queueOnly);
      }
    }, 10000);
  }

  /* ---------- New analysis ------------------------------------------------ */
  function renderNew() {
    var accepted = [".pdf", ".docx", ".xlsx"];
    var linked = /[?&]project=([^&]+)/.exec(window.location.hash || "");
    var linkedProject = linked ? decodeURIComponent(linked[1]) : null;
    view.innerHTML =
      '<header class="app__head"><div><span class="eyebrow">New analysis</span><h1 style="margin-top:10px">Upload a tender pack</h1>' +
      '<p class="muted" style="margin-top:6px">PDF, DOCX and XLSX files. Each file is checked, scanned and encrypted before processing.</p></div></header>' +
      (linkedProject
        ? '<div class="notice notice--info">This tender is linked to a pre-tender project. Analysis is allowed only after a participate decision.</div>'
        : "") +
      '<form id="uploadForm" class="panel" novalidate>' +
      '<div class="field"><label for="tenderName">Tender name</label>' +
      '<input class="input" id="tenderName" maxlength="200" placeholder="for example, Mahad Colony Residential Package"></div>' +
      '<input id="files" type="file" multiple hidden accept="' + accepted.join(",") + '">' +
      '<label class="dropzone" id="dropzone" for="files">' +
      "<b>Drop files here or click to choose</b><span class=\"small muted\">Up to 25 files, 50 MB each</span>" +
      '</label>' +
      '<div class="file-list" id="fileList"></div>' +
      '<div class="row" style="justify-content:flex-end;margin-top:22px">' +
      '<button class="btn btn--primary" id="submitUpload" type="submit" disabled>Start analysis</button></div>' +
      "</form>";

    var input = document.getElementById("files");
    var drop = document.getElementById("dropzone");
    var list = document.getElementById("fileList");
    var submit = document.getElementById("submitUpload");
    var selected = [];

    function refresh() {
      list.innerHTML = selected.length
        ? selected.map(function (f) {
            return esc(f.name) + " &middot; " + (f.size / 1024 / 1024).toFixed(2) + " MB";
          }).join("<br>")
        : "";
      submit.disabled = selected.length === 0;
    }

    function take(files) {
      selected = Array.prototype.slice.call(files).filter(function (f) {
        var ok = accepted.some(function (ext) { return f.name.toLowerCase().endsWith(ext); });
        if (!ok) A.toast(f.name + " is not a supported file type.", "error");
        return ok;
      }).slice(0, 25);
      refresh();
    }

    input.addEventListener("change", function () { take(input.files); });
    ["dragenter", "dragover"].forEach(function (name) {
      drop.addEventListener(name, function (event) { event.preventDefault(); drop.classList.add("is-over"); });
    });
    ["dragleave", "drop"].forEach(function (name) {
      drop.addEventListener(name, function (event) { event.preventDefault(); drop.classList.remove("is-over"); });
    });
    drop.addEventListener("drop", function (event) { take(event.dataTransfer.files); });

    document.getElementById("uploadForm").addEventListener("submit", async function (event) {
      event.preventDefault();
      if (!selected.length) return;
      submit.disabled = true;
      submit.textContent = "Uploading...";
      var form = new FormData();
      var name = document.getElementById("tenderName").value.trim();
      if (name) form.append("name", name);
      if (linkedProject) form.append("project_id", linkedProject);
      selected.forEach(function (file) { form.append("files", file, file.name); });
      try {
        var tender = await A.api.request("/tenders", { method: "POST", form: form });
        A.toast("Analysis started for " + tender.name + ".", "ok");
        window.location.hash = "#/tender/" + tender.id;
      } catch (error) {
        A.toast(error.message, "error");
        submit.disabled = false;
        submit.textContent = "Start analysis";
      }
    });
  }

  /* ---------- Tender detail ---------------------------------------------- */
  function stageGrid(status) {
    var index = STAGES.findIndex(function (s) { return s[0] === status; });
    if (status === "approved" || status === "review") index = STAGES.length;
    return '<div class="stages">' + STAGES.map(function (stage, i) {
      var cls = i < index ? "is-done" : i === index ? "is-active" : "";
      if (status === "approved" || status === "review") cls = "is-done";
      return '<div class="stage ' + cls + '"><b>' + esc(stage[1]) + "</b>" +
        (cls === "is-done" ? "Complete" : cls === "is-active" ? "In progress" : "Waiting") + "</div>";
    }).join("") + "</div>";
  }

  async function renderTender(id) {
    loading();
    var tender;
    try {
      tender = await A.api.request("/tenders/" + encodeURIComponent(id));
    } catch (error) {
      return errorView(error);
    }
    var inProgress = !DONE_STATES[tender.status] && tender.status !== "approved";
    view.innerHTML =
      '<header class="app__head"><div><a class="small muted" href="#/tenders">&larr; All tenders</a>' +
      '<h1 style="margin-top:10px">' + esc(tender.name) + "</h1>" +
      '<div class="row" style="margin-top:10px">' + statusPill(tender.status) +
      '<span class="small muted">' + esc(tender.progress_message) + "</span></div></div>" +
      '<div class="small muted">Created ' + esc(A.formatDate(tender.created_at)) + "</div></header>" +
      (tender.error ? '<div class="notice notice--error" role="alert">' + esc(tender.error) + "</div>" : "") +
      '<section class="panel"><div class="panel__head"><b>Progress</b><span class="small muted">' +
      (inProgress ? "Updates automatically" : "") + "</span></div>" + stageGrid(tender.status) + "</section>" +
      '<section class="panel" id="filesPanel"><div class="panel__head"><b>Files</b></div><table class="table"><tbody>' +
      tender.files.map(function (f) {
        return "<tr><td>" + esc(f.name) + '</td><td class="small muted">' + esc(f.extension.toUpperCase()) + "</td>" +
          '<td class="num small muted">' + (f.size_bytes / 1024).toFixed(0) + " KB</td></tr>";
      }).join("") + "</tbody></table></section>" +
      '<div id="reviewArea"></div>';

    if (inProgress) {
      startPolling(function () {
        if (window.location.hash === "#/tender/" + id) renderTender(id);
      }, 3000);
    } else {
      stopPolling();
    }
    if (tender.status === "review" || tender.status === "approved") {
      await renderReview(tender);
    }
  }

  /* ---------- Review and report ----------------------------------------- */
  async function renderReview(tender) {
    var area = document.getElementById("reviewArea");
    if (!area) return;
    var canReview = me.role === "reviewer" || me.role === "admin";
    var answers = [];
    if (canReview) {
      try {
        answers = await A.api.request("/tenders/" + encodeURIComponent(tender.id) + "/answers");
      } catch (error) {
        area.innerHTML = '<div class="notice notice--error" role="alert">' + esc(error.message) + "</div>";
        return;
      }
    }
    var flagged = answers.filter(function (a) { return a.flagged && !a.excluded && !a.reviewed_at; }).length;
    var reviewPanel = "";
    if (canReview) {
      reviewPanel =
        '<section class="panel" id="answersPanel"><div class="panel__head">' +
        '<div><b>Answers</b><div class="small muted">' + answers.length + " questions · " + flagged + " awaiting review</div></div>" +
        '<div class="row"><select class="select" id="filterStatus" style="height:38px;width:auto">' +
        '<option value="all">All</option><option value="flag">Needs review</option><option value="verified">Verified</option>' +
        '<option value="not_found">Not found</option><option value="reviewed">Reviewed</option></select>' +
        '<input class="input" id="filterText" placeholder="Search" style="height:38px;width:220px"></div></div>' +
        '<div class="table-wrap"><table class="table"><thead><tr><th>ID</th><th>Question</th><th>Status</th>' +
        "<th>Answer and source</th><th></th></tr></thead><tbody id=\"answerRows\"></tbody></table></div></section>";
    }
    var approveBar = "";
    if (tender.status === "review" && (me.role === "reviewer" || me.role === "admin")) {
      approveBar =
        '<section class="panel"><div class="between"><div><b>Approve the analysis</b>' +
        '<div class="small muted" style="margin-top:4px">' + (flagged ? flagged + " flagged answer(s) must be reviewed first." :
          "All flagged answers are reviewed. Approval locks this analysis.") + "</div></div>" +
        '<button class="btn btn--primary" id="approveBtn" ' + (flagged ? "disabled" : "") + ">Approve</button></div></section>";
    }
    var reportPanel = "";
    if (tender.status === "approved") {
      reportPanel =
        '<section class="panel"><div class="between"><div><b>Reports</b><div class="small muted" style="margin-top:4px">' +
        "Approved by " + esc(tender.approved_by || "a reviewer") + ". Each download creates a new version in the tender's output folder.</div></div>" +
        '<div class="row"><button class="btn btn--ghost btn--sm" data-format="pdf">Download PDF</button>' +
        '<button class="btn btn--ghost btn--sm" data-format="docx">Download DOCX</button></div></div></section>';
    }
    area.innerHTML = approveBar + reportPanel + reviewPanel;

    if (canReview) {
      drawAnswers(tender.id, answers);
      document.getElementById("filterStatus").addEventListener("change", function () { drawAnswers(tender.id, answers); });
      document.getElementById("filterText").addEventListener("input", function () { drawAnswers(tender.id, answers); });
    }
    var approve = document.getElementById("approveBtn");
    if (approve) approve.addEventListener("click", function () { approveTender(tender.id); });
    area.querySelectorAll("[data-format]").forEach(function (button) {
      button.addEventListener("click", function () { downloadReport(tender.id, button.getAttribute("data-format"), button); });
    });
  }

  function drawAnswers(tenderId, answers) {
    var body = document.getElementById("answerRows");
    if (!body) return;
    var filter = document.getElementById("filterStatus").value;
    var text = document.getElementById("filterText").value.trim().toLowerCase();
    var shown = answers.filter(function (a) {
      var matchesFilter =
        filter === "all" ||
        (filter === "flag" && a.flagged && !a.reviewed_at && !a.excluded) ||
        (filter === "verified" && a.status === "verified") ||
        (filter === "not_found" && a.status === "not_found") ||
        (filter === "reviewed" && (a.reviewer_corrected || (a.flagged && a.reviewed_at)));
      var matchesText = !text || (a.question + " " + a.question_id + " " + (a.value || "")).toLowerCase().indexOf(text) !== -1;
      return matchesFilter && matchesText;
    }).slice(0, 400);

    body.innerHTML = shown.map(function (a) {
      var source = a.citations && a.citations.length
        ? esc(a.citations[0].document_name) + ", p. " + esc(a.citations[0].page)
        : "";
      var answer = a.status === "not_found"
        ? '<span style="color:var(--danger);font-style:italic">Not found in tender documents</span>'
        : esc(a.value || "");
      return "<tr" + (a.excluded ? ' style="opacity:.5"' : "") + ">" +
        '<td class="small muted" style="white-space:nowrap">' + esc(a.question_id) + "</td>" +
        "<td>" + esc(a.question) + (a.flag_reason ? '<div class="small muted" style="margin-top:4px">' + esc(a.flag_reason) + "</div>" : "") + "</td>" +
        "<td>" + answerPill(a) + (a.excluded ? '<div class="small muted" style="margin-top:6px">Excluded</div>' : "") + "</td>" +
        "<td>" + answer + (source ? '<div class="small muted" style="margin-top:6px;padding-left:8px;border-left:2px solid var(--accent)">' + source + "</div>" : "") + "</td>" +
        '<td class="num"><div class="row" style="justify-content:flex-end;gap:6px">' +
        '<button class="btn btn--ghost btn--sm" data-act="confirm" data-q="' + esc(a.question_id) + '">Confirm</button>' +
        '<button class="btn btn--ghost btn--sm" data-act="correct" data-q="' + esc(a.question_id) + '">Correct</button>' +
        '<button class="btn btn--ghost btn--sm" data-act="exclude" data-q="' + esc(a.question_id) + '" data-val="' + (a.excluded ? "0" : "1") + '">' + (a.excluded ? "Include" : "Exclude") + "</button>" +
        "</div></td></tr>";
    }).join("") || '<tr><td colspan="5" class="empty">No answers match these filters.</td></tr>';

    body.querySelectorAll("button[data-act]").forEach(function (button) {
      button.addEventListener("click", function () {
        var qid = button.getAttribute("data-q");
        var answer = answers.find(function (a) { return a.question_id === qid; });
        var act = button.getAttribute("data-act");
        if (act === "correct") return openCorrection(tenderId, answer);
        var body2 = act === "confirm" ? { confirmed: true } : { excluded: button.getAttribute("data-val") === "1" };
        saveReview(tenderId, qid, body2, answers);
      });
    });
  }

  async function saveReview(tenderId, qid, body, answers) {
    try {
      var updated = await A.api.request(
        "/tenders/" + encodeURIComponent(tenderId) + "/answers/" + encodeURIComponent(qid),
        { method: "PATCH", body: body }
      );
      var index = answers.findIndex(function (a) { return a.question_id === qid; });
      if (index !== -1) answers[index] = updated;
      A.toast("Saved " + qid + ".", "ok");
      refreshCounts(tenderId);
    } catch (error) {
      A.toast(error.message, "error");
    }
  }

  function refreshCounts(tenderId) {
    if (window.location.hash !== "#/tender/" + tenderId) return;
    A.api.request("/tenders/" + encodeURIComponent(tenderId))
      .then(renderReview)
      .catch(function (error) { A.toast(error.message, "error"); });
  }

  function openCorrection(tenderId, answer) {
    var source = answer.citations && answer.citations[0];
    var overlay = document.createElement("div");
    overlay.className = "panel";
    overlay.setAttribute("role", "dialog");
    overlay.setAttribute("aria-modal", "true");
    overlay.setAttribute("aria-label", "Correct answer " + answer.question_id);
    overlay.style.cssText = "position:fixed;inset:auto 24px 24px auto;width:min(480px,calc(100vw - 48px));z-index:90;box-shadow:var(--shadow-lg)";
    overlay.innerHTML =
      '<div class="between" style="margin-bottom:14px"><b>Correct ' + esc(answer.question_id) + '</b>' +
      '<button class="btn btn--ghost btn--sm" data-close>Close</button></div>' +
      '<div class="small muted" style="margin-bottom:14px">' + esc(answer.question) + "</div>" +
      '<div class="field"><label for="corrValue">Corrected value</label><input class="input" id="corrValue" value="' + esc(answer.value || "") + '"></div>' +
      '<div class="field"><label for="corrQuote">Exact quote from the source (at least 8 characters)</label>' +
      '<textarea class="input" id="corrQuote" rows="3" style="height:auto;padding:12px">' + esc(source ? source.quote : "") + "</textarea></div>" +
      '<div class="small muted" style="margin-bottom:14px">Citing ' + esc(source ? source.document_name + ", p. " + source.page : "the original source") +
      ". The quote must appear in that passage.</div>" +
      '<div class="row" style="justify-content:flex-end"><button class="btn btn--primary" data-save>Save correction</button></div>';
    document.body.appendChild(overlay);
    overlay.querySelector("[data-close]").addEventListener("click", function () { overlay.remove(); });
    overlay.querySelector("[data-save]").addEventListener("click", async function () {
      var value = document.getElementById("corrValue").value.trim();
      var quote = document.getElementById("corrQuote").value.trim();
      if (!value || !source) return A.toast("A value and an existing source are required.", "error");
      try {
        await A.api.request("/tenders/" + encodeURIComponent(tenderId) + "/answers/" + encodeURIComponent(answer.question_id), {
          method: "PATCH",
          body: { value: value, citations: [{ chunk_id: source.chunk_id, page: source.page, quote: quote }] }
        });
        overlay.remove();
        A.toast("Correction saved and checked.", "ok");
        refreshCounts(tenderId);
      } catch (error) {
        A.toast(error.message, "error");
      }
    });
  }

  async function approveTender(tenderId) {
    if (!window.confirm("Approve this analysis? Approval locks the answers and summaries.")) return;
    try {
      await A.api.request("/tenders/" + encodeURIComponent(tenderId) + "/approve", { method: "POST" });
      A.toast("Analysis approved.", "ok");
      renderTender(tenderId);
    } catch (error) {
      A.toast(error.message, "error");
    }
  }

  async function downloadReport(tenderId, format, button) {
    var label = button.textContent;
    button.disabled = true;
    button.textContent = "Preparing...";
    try {
      var response = await A.api.request("/tenders/" + encodeURIComponent(tenderId) + "/report?format=" + format,
        { method: "POST", raw: true });
      var disposition = response.headers.get("Content-Disposition") || "";
      var match = /filename="?([^";]+)"?/.exec(disposition);
      var filename = match ? match[1] : "report." + format;
      var blob = await response.blob();
      var url = URL.createObjectURL(blob);
      var link = document.createElement("a");
      link.href = url;
      link.download = filename;
      document.body.appendChild(link);
      link.click();
      link.remove();
      setTimeout(function () { URL.revokeObjectURL(url); }, 4000);
      A.toast("Report downloaded. A copy is filed in the tender folder.", "ok");
    } catch (error) {
      A.toast(error.message, "error");
    } finally {
      button.disabled = false;
      button.textContent = label;
    }
  }

  /* ---------- Pre-tender (Module 1) -------------------------------------- */
  var STAGE_LABEL = {
    pre_tender: ["Pre-tender analysis", "pill--progress"],
    tender: ["Participating", "pill--verified"],
    closed: ["Not participating", "pill--neutral"]
  };
  var RUN_LABEL = { queued: "Queued", running: "Running", done: "Ready", failed: "Failed" };
  var PRE_ACCEPTED = [".pdf", ".docx", ".xlsx"];
  var ENC = encodeURIComponent;

  function canChangeProject(project) {
    return me.role === "admin" || (me.role === "analyst" && project.created_by === me.sub);
  }

  function stagePill(stage) {
    var label = STAGE_LABEL[stage] || [stage, "pill--neutral"];
    return '<span class="pill ' + label[1] + '">' + esc(label[0]) + "</span>";
  }

  function factPill(status) {
    if (status === "found") return '<span class="pill pill--verified">Found</span>';
    if (status === "conflicting") return '<span class="pill pill--reviewed">Conflicting</span>';
    return '<span class="pill pill--neutral">Not stated</span>';
  }

  function factValue(answer) {
    if (answer.status === "not_stated" || !answer.value) return '<span class="muted">Not stated in documents</span>';
    var note = answer.changed_from
      ? '<div class="small muted">Changed by corrigendum from: ' + esc(answer.changed_from) + "</div>"
      : "";
    return esc(answer.value) + note;
  }

  function factSource(answer) {
    var citation = answer.citations && answer.citations[0];
    return citation ? esc(citation.document) + ", p. " + esc(citation.page) : '<span class="muted">-</span>';
  }

  function dateOnly(iso) {
    var date = new Date(iso + "T00:00:00");
    if (isNaN(date.getTime())) return iso;
    return date.toLocaleDateString("en-GB", { day: "2-digit", month: "short", year: "numeric" });
  }

  function dropzoneMarkup(inputId) {
    return '<input id="' + inputId + '" type="file" multiple hidden accept="' + PRE_ACCEPTED.join(",") + '">' +
      '<label class="dropzone" for="' + inputId + '"><b>Drop files here or click to choose</b>' +
      '<span class="small muted">PDF, DOCX or XLSX · up to 10 files · 50 MB each</span></label>' +
      '<div class="file-list" id="' + inputId + 'List"></div>';
  }

  /* Wires a file input. Returns a getter for the selected files; onChange receives the file array. */
  function bindFilePicker(inputId, onChange) {
    var input = document.getElementById(inputId);
    var list = document.getElementById(inputId + "List");
    var selected = [];
    input.addEventListener("change", function () {
      selected = Array.prototype.slice.call(input.files).filter(function (file) {
        var ok = PRE_ACCEPTED.some(function (ext) { return file.name.toLowerCase().endsWith(ext); });
        if (!ok) A.toast(file.name + " is not a supported file type.", "error");
        return ok;
      }).slice(0, 10);
      list.innerHTML = selected.map(function (file) {
        return esc(file.name) + " &middot; " + (file.size / 1024 / 1024).toFixed(2) + " MB";
      }).join("<br>");
      if (onChange) onChange(selected);
    });
    return function () { return selected; };
  }

  /* ---------- Pre-tender list and new project ----------------------------- */
  /* Deletes only when the typed name matches the project name exactly. The server checks it again. */
  function openDeleteDialog(project, onDeleted) {
    var backdrop = document.createElement("div");
    backdrop.className = "pre-modal-backdrop";
    backdrop.innerHTML =
      '<div class="panel pre-modal" role="dialog" aria-modal="true" aria-labelledby="preDeleteTitle">' +
      '<h2 id="preDeleteTitle" style="margin-bottom:8px">Delete pre-tender project</h2>' +
      '<p class="small muted">This permanently deletes <b>' + esc(project.name) +
      "</b> with its documents, analysis runs, answers and snapshot PDFs. It cannot be undone.</p>" +
      '<div class="field" style="margin-top:14px"><label for="preDeleteName">Type the project name to confirm</label>' +
      '<input class="input" id="preDeleteName" autocomplete="off"></div>' +
      '<div class="row" style="justify-content:flex-end;gap:10px;margin-top:18px">' +
      '<button class="btn btn--ghost" id="preDeleteCancel" type="button">Cancel</button>' +
      '<button class="btn btn--danger" id="preDeleteConfirm" type="button" disabled>Delete project</button></div></div>';
    document.body.appendChild(backdrop);

    var input = backdrop.querySelector("#preDeleteName");
    var confirmButton = backdrop.querySelector("#preDeleteConfirm");
    function matches() { return input.value === project.name; }
    function onKey(event) { if (event.key === "Escape") close(); }
    function close() {
      document.removeEventListener("keydown", onKey);
      backdrop.remove();
    }

    document.addEventListener("keydown", onKey);
    input.addEventListener("input", function () { confirmButton.disabled = !matches(); });
    backdrop.querySelector("#preDeleteCancel").addEventListener("click", close);
    backdrop.addEventListener("click", function (event) { if (event.target === backdrop) close(); });
    confirmButton.addEventListener("click", async function () {
      if (!matches()) return;
      confirmButton.disabled = true;
      confirmButton.textContent = "Deleting...";
      try {
        await A.api.request("/projects/" + ENC(project.id), { method: "DELETE", body: { confirm_name: input.value } });
        close();
        A.toast("Project deleted.", "ok");
        onDeleted();
      } catch (error) {
        A.toast(error.message, "error");
        confirmButton.textContent = "Delete project";
        confirmButton.disabled = !matches();
      }
    });
    input.focus();
  }

  async function renderPretenderList() {
    loading();
    var projects;
    try {
      projects = await A.api.request("/projects");
    } catch (error) {
      return errorView(error);
    }
    var rows = projects.map(function (p) {
      return '<tr><td><a href="#/pretender/project/' + esc(p.id) + '" style="color:var(--ink);font-weight:600">' +
        esc(p.name) + '</a><div class="small muted">' + esc(p.files.length) + " document(s)</div></td>" +
        "<td>" + stagePill(p.stage) + "</td>" +
        '<td class="small muted">' + esc(p.created_by) + "</td>" +
        '<td class="small muted">' + esc(A.formatDate(p.updated_at)) + "</td>" +
        '<td class="num"><a class="btn btn--ghost btn--sm" href="#/pretender/project/' + esc(p.id) + '">Open</a>' +
        (canChangeProject(p) ? ' <button class="btn btn--danger btn--sm" data-delete="' + esc(p.id) + '" type="button">Delete</button>' : "") +
        "</td></tr>";
    }).join("");
    view.innerHTML =
      '<header class="app__head"><div><span class="eyebrow">Pre-tender</span><h1 style="margin-top:10px">Pre-tender projects</h1>' +
      '<p class="muted" style="margin-top:6px">Screen each opportunity before you buy the tender. Tender analysis unlocks only after a participate decision.</p></div>' +
      (me.role !== "reviewer" ? '<a class="btn btn--primary" href="#/pretender/new">New project</a>' : "") + "</header>" +
      '<section class="panel">' + (projects.length
        ? '<div class="table-wrap"><table class="table"><thead><tr><th>Project</th><th>Stage</th><th>Owner</th><th>Updated</th><th></th></tr></thead><tbody>' +
          rows + "</tbody></table></div>"
        : '<div class="empty"><h3>No pre-tender projects yet</h3><p class="small">Upload the public pre-tender documents of a tender to get a one-page snapshot.</p>' +
          (me.role !== "reviewer" ? '<a class="btn btn--primary" href="#/pretender/new" style="margin-top:14px">New project</a>' : "") +
          "</div>") + "</section>";

    view.querySelectorAll("[data-delete]").forEach(function (button) {
      button.addEventListener("click", function () {
        var project = projects.find(function (p) { return p.id === button.getAttribute("data-delete"); });
        if (project) openDeleteDialog(project, renderPretenderList);
      });
    });
  }

  function renderPretenderNew() {
    view.innerHTML =
      '<header class="app__head"><div><span class="eyebrow">Pre-tender</span><h1 style="margin-top:10px">New pre-tender project</h1>' +
      '<p class="muted" style="margin-top:6px">Upload the public pre-tender documents: notice inviting tender, project brief, summary BOQ, drawings or corrigenda.</p></div></header>' +
      '<form id="preForm" class="panel" novalidate>' +
      '<div class="field"><label for="projectName">Project name</label>' +
      '<input class="input" id="projectName" maxlength="200" placeholder="for example, Mahad Colony Phase 2"></div>' +
      dropzoneMarkup("preFiles") +
      '<div class="row" style="justify-content:flex-end;margin-top:22px">' +
      '<button class="btn btn--primary" id="preSubmit" type="submit" disabled>Create project and upload</button></div></form>';
    var getFiles = bindFilePicker("preFiles", function (files) {
      document.getElementById("preSubmit").disabled = files.length === 0;
    });
    document.getElementById("preForm").addEventListener("submit", async function (event) {
      event.preventDefault();
      var name = document.getElementById("projectName").value.trim();
      var files = getFiles();
      if (!name) return A.toast("Enter a project name.", "error");
      if (!files.length) return;
      var submit = document.getElementById("preSubmit");
      submit.disabled = true;
      submit.textContent = "Uploading...";
      var project = null;
      try {
        project = await A.api.request("/projects", { method: "POST", body: { name: name } });
        var form = new FormData();
        files.forEach(function (file) { form.append("files", file, file.name); });
        await A.api.request("/projects/" + ENC(project.id) + "/pre-tender/documents", { method: "POST", form: form });
        A.toast("Project created and documents uploaded.", "ok");
      } catch (error) {
        A.toast(error.message, "error");
      }
      if (project) {
        window.location.hash = "#/pretender/project/" + project.id;
      } else {
        submit.disabled = false;
        submit.textContent = "Create project and upload";
      }
    });
  }

  /* ---------- Pre-tender project ------------------------------------------ */
  function documentsSection(project, change) {
    var html = '<section class="panel"><div class="panel__head"><b>1. Pre-tender documents</b>' +
      '<span class="small muted">' + project.files.length + " of 10</span></div>";
    if (project.files.length) {
      html += '<table class="table"><tbody>' + project.files.map(function (f) {
        return "<tr><td>" + esc(f.name) + '</td><td class="small muted">' + esc(f.extension.toUpperCase()) + "</td>" +
          '<td class="num small muted">' + (f.size_bytes / 1024).toFixed(0) + " KB</td></tr>";
      }).join("") + "</tbody></table>";
    } else {
      html += '<p class="small muted">No documents uploaded yet.</p>';
    }
    if (change && project.stage === "pre_tender" && !project.files.length) {
      html += '<div style="margin-top:14px">' + dropzoneMarkup("addFiles") +
        '<div class="row" style="justify-content:flex-end;margin-top:12px">' +
        '<button class="btn btn--ghost" id="addDocs" type="button" disabled>Add documents</button></div></div>';
    }
    return html + "</section>";
  }

  var PRE_STAGES = [
    ["parsing", "Reading documents"],
    ["indexing", "Indexing passages"],
    ["answering", "Answering questions"],
    ["composing", "Writing the summary"],
    ["rendering", "Preparing the PDF"],
    ["done", "Complete"]
  ];

  function preProgressMarkup(run) {
    var pct = Math.max(0, Math.min(100, Number(run.progress) || 0));
    var index = PRE_STAGES.findIndex(function (stage) { return stage[0] === run.stage; });
    var cards = PRE_STAGES.map(function (stage, i) {
      var cls = i < index ? "is-done" : i === index ? "is-active" : "";
      return '<div class="stage ' + cls + '"><b>' + esc(stage[1]) + "</b>" +
        (cls === "is-done" ? "Complete" : cls === "is-active" ? "In progress" : "Waiting") + "</div>";
    }).join("");
    return '<div class="pre-progress"><div class="row" style="justify-content:space-between;margin-bottom:8px">' +
      "<span class=\"small\"><b>" + esc(run.progress_message) + '</b></span><span class="small muted">' + pct + "% complete</span></div>" +
      '<div class="pre-progress__track" role="progressbar" aria-valuemin="0" aria-valuemax="100" aria-valuenow="' + pct + '">' +
      '<div class="pre-progress__fill" style="width:' + pct + '%"></div></div>' +
      '<div class="stages" style="margin-top:14px">' + cards + "</div></div>";
  }

  function analysisSection(project, run, change, busy) {
    var status = run ? (RUN_LABEL[run.status] || run.status) : "Not run yet";
    var html = '<section class="panel"><div class="panel__head"><b>2. Analysis</b><span class="small muted">' +
      esc(status) + "</span></div>";
    if (run && run.status === "failed") {
      html += '<div class="notice notice--error" role="alert">' + esc(run.error || "The analysis failed.") + "</div>";
    }
    if (busy) {
      html += preProgressMarkup(run);
    } else if (run && run.status === "done") {
      html += '<p class="small muted">Completed ' + esc(A.formatDate(run.finished_at)) + " · question bank v" +
        esc(run.bank_version) + " · " + esc(run.llm_calls) + " model calls</p>";
    }
    if (change && project.stage === "pre_tender" && project.files.length && !busy) {
      html += '<div class="row" style="justify-content:flex-end"><button class="btn btn--primary" id="runAnalysis" type="button">' +
        (run ? "Run again" : "Run pre-tender analysis") + "</button></div>";
    }
    return html + "</section>";
  }

  function snapshotSection(snapshot) {
    var figures = snapshot.figures.map(function (f) {
      var value = f.status === "found" ? (f.date ? dateOnly(f.date) : f.value) : "Not stated";
      return '<div class="kpi"><span>' + esc(f.label) + "</span><b>" + esc(value) + "</b></div>";
    }).join("");
    var indicators = snapshot.indicators.map(function (i) {
      return "<span><b>" + esc(i.label) + ":</b> " + esc(i.value) + "</span>";
    }).join(" &middot; ");
    var flags = snapshot.flags.map(function (flag) {
      var cls = flag.type === "opportunity" ? "pill--verified" : flag.type === "missing" ? "pill--reviewed" : "pill--not_found";
      return '<div class="row" style="align-items:flex-start;margin-top:8px"><span class="pill ' + cls + '">' +
        esc(flag.type) + "</span><span>" + esc(flag.text) + "</span></div>";
    }).join("") || '<p class="small muted">No points to note.</p>';
    return '<section class="panel"><div class="panel__head"><b>3. Snapshot</b>' +
      '<div class="row"><button class="btn btn--ghost btn--sm" data-download="pdf" type="button">Download PDF</button>' +
      '<button class="btn btn--ghost btn--sm" data-download="json" type="button">Download JSON</button></div></div>' +
      '<h3 style="margin-bottom:6px">' + esc(snapshot.headline) + "</h3>" +
      '<p class="muted">' + esc(snapshot.summary) + "</p>" +
      '<div class="kpis" style="margin-top:14px">' + figures + "</div>" +
      (indicators ? '<p class="small" style="margin-top:14px">' + indicators + "</p>" : "") +
      '<h3 style="margin:18px 0 4px">Points to note</h3>' + flags +
      '<p class="small muted" style="margin-top:14px">' + esc(snapshot.disclaimer) + "</p></section>";
  }

  function registerSection(answers) {
    var found = answers.filter(function (a) { return a.status === "found"; }).length;
    var rows = answers.map(function (a) {
      return '<tr><td class="small muted">' + esc(a.question_id) + "</td><td>" + esc(a.question) + "</td><td>" +
        factValue(a) + '</td><td class="small">' + factSource(a) + "</td><td>" + factPill(a.status) + "</td></tr>";
    }).join("");
    return '<section class="panel"><div class="panel__head"><b>4. Question register</b>' +
      '<span class="small muted">' + found + " of " + answers.length + " found</span></div>" +
      '<div class="table-wrap"><table class="table"><thead><tr><th>ID</th><th>Question</th><th>Answer</th>' +
      "<th>Source</th><th>Status</th></tr></thead><tbody>" + rows + "</tbody></table></div></section>";
  }

  function decisionSection(project, run) {
    var canDecide = canChangeProject(project) && project.stage === "pre_tender" && run && run.status === "done";
    var html = '<section class="panel"><div class="panel__head"><b>5. Decision</b></div>';
    if (project.stage === "tender") {
      html += '<div class="notice notice--ok">You chose to participate. Tender analysis is unlocked for this project.</div>' +
        '<div class="row" style="margin-top:14px"><a class="btn btn--primary" href="#/new?project=' + ENC(project.id) +
        '">Upload the tender documents</a></div>';
    } else if (project.stage === "closed") {
      html += '<div class="notice notice--info">You chose not to participate. The snapshot stays available.</div>';
      if (canChangeProject(project)) {
        html += '<div class="row" style="margin-top:14px"><button class="btn btn--ghost" data-decision="reopen" type="button">Reopen project</button></div>';
      }
    } else if (canDecide) {
      html += '<p class="small muted">Read the snapshot, then record your decision. The decision to participate stays with you.</p>' +
        '<div class="field" style="margin-top:12px"><label for="decisionReason">Reason (optional)</label>' +
        '<input class="input" id="decisionReason" maxlength="500" placeholder="for example, scope fits our capability"></div>' +
        '<div class="row" style="justify-content:flex-end;gap:10px">' +
        '<button class="btn btn--ghost" data-decision="not_participating" type="button">Not participating</button>' +
        '<button class="btn btn--primary" data-decision="participate" type="button">Participate</button></div>';
    } else {
      html += '<p class="small muted">The decision opens when the snapshot is ready.</p>';
    }
    if (project.decisions.length) {
      html += '<table class="table" style="margin-top:14px"><tbody>' + project.decisions.map(function (d) {
        return "<tr><td>" + esc(d.decision.replace(/_/g, " ")) + '</td><td class="small muted">' + esc(d.decided_by) +
          '</td><td class="small muted">' + esc(A.formatDate(d.decided_at)) + '</td><td class="small">' +
          esc(d.reason || "") + "</td></tr>";
      }).join("") + "</tbody></table>";
    }
    return html + "</section>";
  }

  async function downloadPretender(projectId, format, button) {
    var label = button.textContent;
    button.disabled = true;
    button.textContent = "Preparing...";
    try {
      var response = await A.api.request("/projects/" + ENC(projectId) + "/pre-tender/report?format=" + format,
        { raw: true });
      var match = /filename="?([^";]+)"?/.exec(response.headers.get("Content-Disposition") || "");
      var blob = await response.blob();
      var url = URL.createObjectURL(blob);
      var link = document.createElement("a");
      link.href = url;
      link.download = match ? match[1] : "pre_tender_snapshot." + format;
      document.body.appendChild(link);
      link.click();
      link.remove();
      setTimeout(function () { URL.revokeObjectURL(url); }, 4000);
    } catch (error) {
      A.toast(error.message, "error");
    } finally {
      button.disabled = false;
      button.textContent = label;
    }
  }

  async function renderPretenderProject(id) {
    loading();
    var project;
    var analysis = null;
    try {
      project = await A.api.request("/projects/" + ENC(id));
      analysis = await A.api.request("/projects/" + ENC(id) + "/pre-tender/analysis").catch(function (error) {
        if (error.status === 404) return null;
        throw error;
      });
    } catch (error) {
      return errorView(error);
    }
    var change = canChangeProject(project);
    var run = analysis ? analysis.run : null;
    var busy = !!run && (run.status === "queued" || run.status === "running");
    var snapshot = analysis ? analysis.snapshot : null;

    var sections = [documentsSection(project, change), analysisSection(project, run, change, busy)];
    if (snapshot) sections.push(snapshotSection(snapshot));
    if (analysis && analysis.answers.length) sections.push(registerSection(analysis.answers));
    sections.push(decisionSection(project, run));

    view.innerHTML =
      '<header class="app__head"><div><a class="small muted" href="#/pretender">&larr; All pre-tender projects</a>' +
      '<h1 style="margin-top:10px">' + esc(project.name) + "</h1>" +
      '<div class="row" style="margin-top:10px">' + stagePill(project.stage) + "</div></div></header>" +
      sections.join("");

    bindProjectActions(project, change);
    if (busy) {
      startPolling(function () {
        if (window.location.hash === "#/pretender/project/" + id) renderPretenderProject(id);
      }, 4000);
    } else {
      stopPolling();
    }
  }

  function bindProjectActions(project, change) {
    var id = project.id;
    var addButton = document.getElementById("addDocs");
    if (addButton && change) {
      var getAdded = bindFilePicker("addFiles", function (files) { addButton.disabled = files.length === 0; });
      addButton.addEventListener("click", async function () {
        var form = new FormData();
        getAdded().forEach(function (file) { form.append("files", file, file.name); });
        addButton.disabled = true;
        try {
          await A.api.request("/projects/" + ENC(id) + "/pre-tender/documents", { method: "POST", form: form });
          A.toast("Documents added.", "ok");
          renderPretenderProject(id);
        } catch (error) {
          A.toast(error.message, "error");
          addButton.disabled = false;
        }
      });
    }

    var runButton = document.getElementById("runAnalysis");
    if (runButton) {
      runButton.addEventListener("click", async function () {
        runButton.disabled = true;
        try {
          await A.api.request("/projects/" + ENC(id) + "/pre-tender/analysis", { method: "POST" });
          A.toast("Analysis queued. The snapshot appears here when it is ready.", "ok");
          renderPretenderProject(id);
        } catch (error) {
          A.toast(error.message, "error");
          runButton.disabled = false;
        }
      });
    }

    view.querySelectorAll("[data-download]").forEach(function (button) {
      button.addEventListener("click", function () {
        downloadPretender(id, button.getAttribute("data-download"), button);
      });
    });

    view.querySelectorAll("[data-decision]").forEach(function (button) {
      button.addEventListener("click", async function () {
        var decision = button.getAttribute("data-decision");
        if (decision === "participate" && !window.confirm("Record that you will participate? This unlocks tender analysis.")) return;
        if (decision === "not_participating" && !window.confirm("Record that you will not participate?")) return;
        var reasonField = document.getElementById("decisionReason");
        var reason = reasonField ? reasonField.value.trim() : "";
        try {
          await A.api.request("/projects/" + ENC(id) + "/decision", {
            method: "POST",
            body: { decision: decision, reason: reason }
          });
          A.toast("Decision recorded.", "ok");
          renderPretenderProject(id);
        } catch (error) {
          A.toast(error.message, "error");
        }
      });
    });
  }

  /* ---------- Start: choose the type of analysis --------------------------- */
  function renderStart() {
    view.innerHTML =
      '<header class="app__head"><div><span class="eyebrow">Workspace</span><h1 style="margin-top:10px">What would you like to analyse?</h1>' +
      '<p class="muted" style="margin-top:6px">Choose the type of analysis to start.</p></div></header>' +
      '<div class="ws-start">' +
      '<a class="ws-start__card" href="#/pretender">' +
      '<span class="ws-start__tag">Before you buy</span>' +
      "<h2>Start pre-tender analysis</h2>" +
      "<p>Screen a tender on eligibility, location, cost, scope and risk, with each figure sourced.</p>" +
      '<span class="ws-start__go">Go to pre-tender &rarr;</span></a>' +
      '<a class="ws-start__card" href="#/tenders">' +
      '<span class="ws-start__tag">After the decision</span>' +
      "<h2>Start tender analysis</h2>" +
      "<p>Analyse a tender pack against the approved questions, then release the report after review.</p>" +
      '<span class="ws-start__go">Go to tender analysis &rarr;</span></a>' +
      "</div>";
  }

  /* ---------- Subscription ----------------------------------------------- */
  function renderSubscription() {
    view.innerHTML =
      '<header class="app__head"><div><span class="eyebrow">Subscription</span><h1 style="margin-top:10px">Subscription plans</h1>' +
      '<p class="muted" style="margin-top:6px">Compare the Individual, Individual Plus and Teams plans, and see which one suits your bid team.</p></div></header>' +
      '<div id="plansRoot"></div>';
    window.AreconPlans.renderAll(document.getElementById("plansRoot"), { mode: "workspace" });
  }

  /* ---------- Router ----------------------------------------------------- */
  function route() {
    stopPolling();
    var hash = window.location.hash || "#/start";
    var match = /^#\/tender\/([^/]+)$/.exec(hash);
    if (match) {
      markNav("tenders");
      return renderTender(decodeURIComponent(match[1]));
    }
    if (hash === "#/new" || hash.indexOf("#/new?") === 0) {
      if (me.role === "reviewer") return (window.location.hash = "#/review");
      markNav("tenders");
      return renderNew();
    }
    if (hash === "#/start") {
      markNav("start");
      return renderStart();
    }
    if (hash === "#/pretender") {
      markNav("pretender");
      return renderPretenderList();
    }
    if (hash === "#/pretender/new") {
      if (me.role === "reviewer") return (window.location.hash = "#/pretender");
      markNav("pretender");
      return renderPretenderNew();
    }
    var pre = /^#\/pretender\/project\/([^/]+)$/.exec(hash);
    if (pre) {
      markNav("pretender");
      return renderPretenderProject(decodeURIComponent(pre[1]));
    }
    if (hash === "#/subscription") {
      markNav("subscription");
      return renderSubscription();
    }
    if (hash === "#/bid-query") {
      markNav("bid-query");
      return window.AreconBidQuery.mount(view);
    }
    if (hash === "#/review") {
      markNav("review");
      return renderTenders(true);
    }
    markNav("tenders");
    return renderTenders(false);
  }

  setupShell();
  window.addEventListener("hashchange", route);
  route();
})();
