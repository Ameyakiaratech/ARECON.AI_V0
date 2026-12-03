/* Arecon workspace: Bid Query. Contractor pre-bid query form and workbook download.
   The client query form follows the same structure and is added later.
   Depends on api.js (window.Arecon). */
(function () {
  "use strict";

  var A = window.Arecon;
  var MAX_QUERIES = 100;
  var CONTROL_CHARS = /[\u0000-\u0008\u000b\u000c\u000e-\u001f\u007f]/;

  var DETAIL_FIELDS = [
    { key: "project_name", label: "Project name", max: 200, required: true, placeholder: "for example, SVKM's Sheth MA School, Andheri" },
    { key: "client_name", label: "Client", max: 200, required: true, placeholder: "for example, Shri Vile Parle Kelawani Mandal" },
    { key: "work_name", label: "Work", max: 200, required: true, placeholder: "for example, Civil work" },
    { key: "vendor_name", label: "Your company (vendor)", max: 200, required: true, placeholder: "Company name as registered" }
  ];

  var QUERY_FIELDS = {
    topic: { label: "Topic", max: 200, required: true, textarea: false, placeholder: "for example, Similar work experience" },
    description: { label: "Description", max: 500, required: false, textarea: false, placeholder: "Item or section the query relates to" },
    reference: { label: "Reference document, page or clause", max: 300, required: false, textarea: false, placeholder: "for example, NIT clause 4.2, page 12" },
    tender_text: { label: "As per tender document", max: 1000, required: false, textarea: true, placeholder: "Quote the tender wording this query refers to" },
    query: { label: "Your query", max: 2000, required: true, textarea: true, placeholder: "State the query clearly and specifically" }
  };
  var QUERY_KEYS = ["topic", "description", "reference", "tender_text", "query"];

  var root = null;   // the workspace view element
  var state = newState();
  var listening = false;

  function newQuery() {
    return { description: "", topic: "", reference: "", tender_text: "", query: "" };
  }

  function newState() {
    return {
      mode: "chooser",
      details: { project_name: "", client_name: "", work_name: "", vendor_name: "" },
      queries: [newQuery()],
      errors: {},
      pending: false,
      result: null
    };
  }

  function esc(value) {
    return A.escapeHtml(value);
  }

  function isActive() {
    return !!document.getElementById("bq-root");
  }

  function checkValue(label, value, max, required) {
    var text = (value || "").trim();
    if (required && !text) return label + " is required.";
    if (text.length > max) return label + " must be " + max + " characters or fewer.";
    if (CONTROL_CHARS.test(text)) return label + " contains characters that cannot be used.";
    return "";
  }

  /* Field paths: "details.<key>" or "queries.<index>.<key>". */
  function pathOf(scope, key, index) {
    return scope === "details" ? "details." + key : "queries." + index + "." + key;
  }

  function specFor(scope, key) {
    if (scope === "details") {
      return DETAIL_FIELDS.filter(function (field) { return field.key === key; })[0];
    }
    return QUERY_FIELDS[key];
  }

  function messageFor(scope, key, index, value) {
    var spec = specFor(scope, key);
    var message = checkValue(spec.label, value, spec.max, spec.required);
    if (message && scope === "queries") message = "Query " + (index + 1) + ": " + message;
    return message;
  }

  function validate() {
    var errors = {};
    DETAIL_FIELDS.forEach(function (field) {
      var message = messageFor("details", field.key, 0, state.details[field.key]);
      if (message) errors[pathOf("details", field.key)] = message;
    });
    if (!state.queries.length) errors.queries = "Add at least one query.";
    if (state.queries.length > MAX_QUERIES) errors.queries = "A form can hold at most " + MAX_QUERIES + " queries.";
    state.queries.forEach(function (item, index) {
      QUERY_KEYS.forEach(function (key) {
        var message = messageFor("queries", key, index, item[key]);
        if (message) errors[pathOf("queries", key, index)] = message;
      });
    });
    return errors;
  }

  function orderOf(path) {
    if (path.indexOf("details.") === 0) return 0;
    if (path === "queries") return 1;
    var parts = path.split(".");
    return 2 + Number(parts[1]) * 10 + QUERY_KEYS.indexOf(parts[2]);
  }

  function fieldId(path) {
    return "bq-" + path.replace(/\./g, "-");
  }

  /* ---------- Rendering ------------------------------------------------------- */

  function header(title, description, crumbs) {
    var trail = crumbs
      ? '<nav class="bq-crumbs" aria-label="Breadcrumb">' + crumbs + "</nav>"
      : '<span class="eyebrow">Bid query</span>';
    return (
      '<header class="app__head"><div>' + trail +
      '<h1 class="bq-title">' + esc(title) + "</h1>" +
      '<p class="muted bq-lead">' + esc(description) + "</p></div></header>"
    );
  }

  function fieldMarkup(scope, key, index, value) {
    var spec = specFor(scope, key);
    var path = pathOf(scope, key, index);
    var id = fieldId(path);
    var error = state.errors[path] || "";
    var attrs =
      ' data-scope="' + scope + '" data-key="' + key + '" data-index="' + index + '" maxlength="' + spec.max + '"';
    var invalid = error ? ' aria-invalid="true" aria-describedby="' + id + '-error"' : "";
    var control = spec.textarea
      ? '<textarea class="bq-textarea" id="' + id + '"' + attrs + ' rows="' + (key === "query" ? 4 : 3) +
        '" placeholder="' + esc(spec.placeholder) + '"' + invalid + ">" + esc(value) + "</textarea>"
      : '<input class="input" id="' + id + '" type="text"' + attrs + ' value="' + esc(value) +
        '" placeholder="' + esc(spec.placeholder) + '"' + invalid + " />";
    return (
      '<div class="field bq-field">' +
      '<div class="bq-field__label"><label for="' + id + '">' + esc(spec.label) +
      (spec.required ? ' <span class="bq-req" aria-hidden="true">*</span>' : "") + "</label>" +
      '<span class="bq-count" data-count-for="' + id + '">' + value.length + " / " + spec.max + "</span></div>" +
      control +
      '<p class="bq-error" id="' + id + '-error"' + (error ? ' role="alert">' + esc(error) : ">") + "</p>" +
      "</div>"
    );
  }

  function queryCardMarkup(item, index) {
    var field = function (key) { return fieldMarkup("queries", key, index, item[key]); };
    return (
      '<article class="bq-query" data-query="' + index + '">' +
      '<header class="bq-query__head"><span class="bq-query__no">Query ' + String(index + 1).padStart(2, "0") + "</span>" +
      '<button class="btn btn--ghost btn--sm" type="button" data-action="remove-query" data-index="' + index + '"' +
      (state.queries.length === 1 ? " disabled" : "") + ">Remove</button></header>" +
      '<div class="bq-query__grid">' + field("topic") + field("description") + field("reference") + "</div>" +
      '<div class="bq-query__wide">' + field("tender_text") + field("query") + "</div>" +
      "</article>"
    );
  }

  function renderQueries() {
    var list = document.getElementById("bq-queries");
    if (list) list.innerHTML = state.queries.map(queryCardMarkup).join("");
    var count = document.getElementById("bq-query-count");
    if (count) count.textContent = state.queries.length + " of " + MAX_QUERIES;
    var add = document.getElementById("bq-add");
    if (add) add.disabled = state.queries.length >= MAX_QUERIES;
    var queriesError = document.getElementById("bq-queries-error");
    if (queriesError) queriesError.textContent = state.errors.queries || "";
  }

  function renderChooser() {
    root.innerHTML =
      '<div id="bq-root">' +
      header("Bid queries", "Send pre-bid queries to the client in the standard format.") +
      '<div class="bq-options">' +
      '<article class="bq-option">' +
      '<span class="pill pill--verified">Available</span>' +
      "<h2>Contractor query</h2>" +
      "<p>Raise pre-bid queries on a tender. Complete the form and download the workbook in the standard pre-bid format.</p>" +
      '<button class="btn btn--primary" type="button" data-action="open-contractor">Start contractor query</button>' +
      "</article>" +
      '<article class="bq-option bq-option--muted">' +
      '<span class="pill pill--neutral">In development</span>' +
      "<h2>Client query</h2>" +
      "<p>Record the client's responses to bidder queries. This option will be added next.</p>" +
      '<button class="btn btn--ghost" type="button" disabled>Not yet available</button>' +
      "</article>" +
      "</div></div>";
  }

  function renderContractor() {
    root.innerHTML =
      '<div id="bq-root">' +
      header(
        "Contractor pre-bid query",
        "Complete the tender details and the queries, then generate the workbook.",
        '<a href="#/bid-query" data-action="back-chooser">Bid query</a><span>/</span><span>Contractor query</span>'
      ) +
      '<form id="bq-form" class="bq-form" novalidate>' +
      '<section class="panel bq-panel"><div class="panel__head"><b>Tender details</b></div>' +
      '<div class="bq-details">' +
      DETAIL_FIELDS.map(function (field) {
        return fieldMarkup("details", field.key, 0, state.details[field.key]);
      }).join("") +
      "</div></section>" +
      '<section class="panel bq-panel"><div class="panel__head"><div><b>Queries</b> ' +
      '<span class="small muted" id="bq-query-count"></span></div>' +
      '<button class="btn btn--ghost btn--sm" type="button" id="bq-add" data-action="add-query">Add query</button></div>' +
      '<p class="bq-error" id="bq-queries-error" role="alert"></p>' +
      '<div id="bq-queries" class="bq-queries"></div></section>' +
      '<div class="bq-actions">' +
      '<button class="btn btn--ghost" type="button" data-action="reset">Clear form</button>' +
      '<button class="btn btn--primary" type="submit" id="bq-submit"' + (state.pending ? " disabled" : "") + ">" +
      (state.pending ? "Generating workbook..." : "Generate workbook") + "</button></div>" +
      "</form></div>";
    renderQueries();
  }

  function renderResult() {
    var file = state.result;
    root.innerHTML =
      '<div id="bq-root">' +
      header(
        "Workbook ready",
        "Download the completed workbook. Each generation creates a new file in the standard format.",
        '<a href="#/bid-query" data-action="back-chooser">Bid query</a><span>/</span><span>Contractor query</span>'
      ) +
      '<section class="panel bq-panel bq-result">' +
      '<div class="notice notice--ok" role="status">The workbook was generated from your form.</div>' +
      '<dl class="bq-summary">' +
      "<div><dt>Vendor</dt><dd>" + esc(file.vendor) + "</dd></div>" +
      "<div><dt>Project</dt><dd>" + esc(file.project) + "</dd></div>" +
      "<div><dt>Queries</dt><dd>" + file.count + "</dd></div>" +
      '<div><dt>File</dt><dd class="bq-file">' + esc(file.filename) + "</dd></div>" +
      "</dl>" +
      '<div class="bq-actions">' +
      '<button class="btn btn--ghost" type="button" data-action="edit">Edit queries</button>' +
      '<button class="btn btn--ghost" type="button" data-action="new">New query</button>' +
      '<button class="btn btn--primary" type="button" data-action="download">Download Excel</button>' +
      "</div></section></div>";
  }

  function render() {
    if (!root) return;
    if (state.mode === "contractor") renderContractor();
    else if (state.mode === "result") renderResult();
    else renderChooser();
  }

  /* ---------- Inline errors ----------------------------------------------------- */

  function setFieldError(el, message) {
    var message_el = document.getElementById(el.id + "-error");
    if (message) {
      el.setAttribute("aria-invalid", "true");
      el.setAttribute("aria-describedby", el.id + "-error");
    } else {
      el.removeAttribute("aria-invalid");
      el.removeAttribute("aria-describedby");
    }
    if (message_el) {
      message_el.textContent = message || "";
      if (message) message_el.setAttribute("role", "alert");
      else message_el.removeAttribute("role");
    }
  }

  function focusFirstError(errors) {
    var paths = Object.keys(errors).sort(function (a, b) { return orderOf(a) - orderOf(b); });
    if (!paths.length) return;
    var el = document.getElementById(fieldId(paths[0]));
    if (el) el.focus();
  }

  /* ---------- Actions ----------------------------------------------------------- */

  function filenameFrom(response) {
    var header = response.headers.get("Content-Disposition") || "";
    var match = /filename="([^"]+)"/.exec(header);
    return match ? match[1] : "PRE-BID QUERIES.xlsx";
  }

  function payload() {
    return {
      project_name: state.details.project_name.trim(),
      client_name: state.details.client_name.trim(),
      work_name: state.details.work_name.trim(),
      vendor_name: state.details.vendor_name.trim(),
      queries: state.queries.map(function (item) {
        return {
          description: item.description.trim(),
          topic: item.topic.trim(),
          reference: item.reference.trim(),
          tender_text: item.tender_text.trim(),
          query: item.query.trim()
        };
      })
    };
  }

  function submit() {
    if (state.pending) return;
    state.errors = validate();
    if (Object.keys(state.errors).length) {
      renderContractor();
      focusFirstError(state.errors);
      A.toast("Please correct the highlighted fields.", "error");
      return;
    }
    state.pending = true;
    renderContractor();
    var body = payload();
    A.api
      .request("/bid-queries/contractor/workbook", { method: "POST", body: body, raw: true })
      .then(function (response) {
        return response.blob().then(function (blob) {
          return { blob: blob, filename: filenameFrom(response) };
        });
      })
      .then(function (file) {
        state.result = {
          blob: file.blob,
          filename: file.filename,
          vendor: body.vendor_name,
          project: body.project_name,
          count: body.queries.length
        };
        state.pending = false;
        state.mode = "result";
        render();
        A.toast("Workbook generated. You can download it now.", "ok");
      })
      .catch(function (error) {
        state.pending = false;
        if (!isActive()) return;
        renderContractor();
        A.toast(error && error.message ? error.message : "The workbook could not be generated.", "error");
      });
  }

  function download() {
    var file = state.result;
    if (!file) return;
    var url = URL.createObjectURL(file.blob);
    var link = document.createElement("a");
    link.href = url;
    link.download = file.filename;
    document.body.appendChild(link);
    link.click();
    link.remove();
    setTimeout(function () { URL.revokeObjectURL(url); }, 4000);
  }

  function addQuery() {
    if (state.queries.length >= MAX_QUERIES) return;
    state.queries.push(newQuery());
    renderQueries();
    var cards = document.querySelectorAll(".bq-query");
    var last = cards[cards.length - 1];
    if (last) {
      last.scrollIntoView({ behavior: "smooth", block: "center" });
      var first = last.querySelector("input");
      if (first) first.focus();
    }
  }

  function removeQuery(index) {
    if (state.queries.length === 1) return;
    state.queries.splice(index, 1);
    Object.keys(state.errors).forEach(function (key) {
      if (key.indexOf("queries.") === 0 || key === "queries") delete state.errors[key];
    });
    renderQueries();
  }

  function onClick(event) {
    if (!isActive()) return;
    var target = event.target.closest("[data-action]");
    if (!target || target.disabled) return;
    var action = target.getAttribute("data-action");
    if (action === "open-contractor") {
      state.mode = "contractor";
      render();
    } else if (action === "back-chooser") {
      event.preventDefault();
      state = newState();
      render();
    } else if (action === "add-query") {
      addQuery();
    } else if (action === "remove-query") {
      removeQuery(Number(target.getAttribute("data-index")));
    } else if (action === "reset") {
      if (window.confirm("Clear the form? The entered details and queries will be removed.")) {
        state = newState();
        state.mode = "contractor";
        render();
      }
    } else if (action === "edit") {
      state.mode = "contractor";
      render();
    } else if (action === "new") {
      state = newState();
      state.mode = "contractor";
      render();
    } else if (action === "download") {
      download();
    }
  }

  function onInput(event) {
    if (!isActive()) return;
    var el = event.target;
    var scope = el.getAttribute("data-scope");
    if (!scope) return;
    var key = el.getAttribute("data-key");
    var index = Number(el.getAttribute("data-index"));
    var value = el.value;
    if (scope === "details") state.details[key] = value;
    else state.queries[index][key] = value;

    var counter = root.querySelector('[data-count-for="' + el.id + '"]');
    if (counter) counter.textContent = value.length + " / " + el.getAttribute("maxlength");

    // A corrected field clears its error straight away; other errors are left for the next check.
    var path = pathOf(scope, key, index);
    if (state.errors[path] && !messageFor(scope, key, index, value)) {
      delete state.errors[path];
      setFieldError(el, "");
    }
  }

  function onBlur(event) {
    if (!isActive()) return;
    var el = event.target;
    var scope = el.getAttribute("data-scope");
    if (!scope) return;
    var key = el.getAttribute("data-key");
    var index = Number(el.getAttribute("data-index"));
    var path = pathOf(scope, key, index);
    var message = messageFor(scope, key, index, el.value);
    if (message) state.errors[path] = message;
    else delete state.errors[path];
    setFieldError(el, message);
  }

  function onSubmit(event) {
    if (!isActive() || event.target.id !== "bq-form") return;
    event.preventDefault();
    submit();
  }

  function listen() {
    if (listening) return;
    listening = true;
    document.addEventListener("click", onClick);
    document.addEventListener("input", onInput);
    document.addEventListener("focusout", onBlur);
    document.addEventListener("submit", onSubmit);
  }

  /* Called by the workspace router for #/bid-query. Each visit starts at the chooser. */
  function mount(view) {
    root = view;
    state = newState();
    listen();
    render();
  }

  window.AreconBidQuery = { mount: mount };
})();
