/* Arecon subscription plans. One source for the public site (subscription.html) and the workspace
   (#/subscription), so the plans, the comparison and the advice cannot drift apart. The content is static. */
(function () {
  "use strict";

  var PLANS = [
    {
      id: "individual",
      name: "Individual",
      summary: "For one bid professional who analyses tenders one at a time.",
      seats: "1 user account",
      features: [
        { text: "Microsoft Entra sign-in for one user" },
        { text: "Pre-tender document upload: drawings, BOQ and specifications" },
        { text: "Pre-tender analysis on eligibility, location, cost, scope and risk" },
        { text: "Original tender document upload: NIT, conditions, BOQ and drawings" },
        { text: "Tender analysis summary report: one consolidated document" },
        { text: "All reports saved to your SharePoint" }
      ],
      reason: "You work alone and need one cited summary for each tender. This plan covers pre-tender screening, the tender analysis and the consolidated summary report."
    },
    {
      id: "individual-plus",
      name: "Individual Plus",
      summary: "The Individual plan, with factor-wise analysis for deeper bid decisions.",
      seats: "1 user account",
      features: [
        { text: "Everything in Individual" },
        { text: "Factor-wise analysis: Legal, Planning and Management, Drawing and Finance", soon: true },
        { text: "A separate analysis document for each of the four factors", soon: true },
        { text: "Tender submission information document, ready to assemble the bid", soon: true }
      ],
      reason: "You work alone but need the legal, planning and management, drawing and finance findings as separate documents, and a submission information document. Individual Plus adds these to everything in Individual."
    },
    {
      id: "teams",
      name: "Teams",
      summary: "A shared workspace for bid teams of up to 10 people.",
      seats: "Up to 10 user accounts",
      features: [
        { text: "Everything in Individual Plus" },
        { text: "Up to 10 Microsoft Entra accounts, created by the team admin" },
        { text: "Create a team for each analysis factor" },
        { text: "Assign roles and tasks to members, for example legal document analysis to one person" },
        { text: "Track the progress of assigned tasks" },
        { text: "Factor-wise analysis for each team", soon: true }
      ],
      reason: "More than one person works on the tender, so the work needs to be split, assigned and tracked. Teams lets the team admin create up to 10 accounts, set up a team for each factor and assign tasks to members."
    }
  ];

  // Each row: label, then the value for Individual, Individual Plus and Teams.
  // true = included, false = not included, "soon" = in development, a string = a value.
  var COMPARE = [
    ["User accounts", ["1", "1", "Up to 10"]],
    ["Microsoft Entra sign-in", [true, true, true]],
    ["Pre-tender document upload and analysis", [true, true, true]],
    ["Original tender document upload", [true, true, true]],
    ["Tender analysis summary report", [true, true, true]],
    ["Factor-wise analysis: Legal, Planning and Management, Drawing, Finance", [false, "soon", "soon"]],
    ["A separate analysis document for each factor", [false, "soon", "soon"]],
    ["Tender submission information document", [false, "soon", "soon"]],
    ["Create teams and assign roles", [false, false, true]],
    ["Assign and track tasks for team members", [false, false, true]],
    ["Reports saved to your SharePoint", [true, true, true]]
  ];

  var QUESTIONS = [
    {
      id: "size",
      label: "How many people will work on tender analysis?",
      options: [
        { value: "solo", text: "Only me" },
        { value: "team", text: "A team of two to ten" }
      ]
    },
    {
      id: "factors",
      label: "Do you need legal, planning and management, drawing and finance findings as separate documents?",
      options: [
        { value: "yes", text: "Yes" },
        { value: "no", text: "No" }
      ]
    }
  ];

  var CHECK = '<svg viewBox="0 0 24 24" width="12" height="12" fill="none" stroke="currentColor" stroke-width="3" ' +
    'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M5 12l5 5 9-10"/></svg>';

  function planCard(plan, mode) {
    var items = plan.features.map(function (feature) {
      var status = feature.soon ? '<span class="pill pill--neutral plan-soon">In development</span>' : "";
      return '<li><span class="plan-check" aria-hidden="true">' + CHECK + "</span><span>" + feature.text + status + "</span></li>";
    }).join("");
    var action = mode === "site"
      ? '<a class="btn btn--primary plan-card__cta" href="/login.html">Sign in to get started</a>'
      : "";
    return '<article class="plan-card" data-plan="' + plan.id + '">' +
      '<h3>' + plan.name + "</h3>" +
      '<p class="muted plan-card__summary">' + plan.summary + "</p>" +
      '<p class="plan-card__price"><b>' + plan.seats + "</b><span>Pricing on request</span></p>" +
      '<ul class="plan-card__list">' + items + "</ul>" +
      action + "</article>";
  }

  function cell(value) {
    if (value === true) return '<span class="plan-check plan-check--on" aria-label="Included">' + CHECK + "</span>";
    if (value === false) return '<span class="plan-dash" aria-label="Not included">&mdash;</span>';
    if (value === "soon") return '<span class="pill pill--neutral plan-soon">In development</span>';
    return "<b>" + value + "</b>";
  }

  function compareTable() {
    var head = "<tr><th>Feature</th>" + PLANS.map(function (plan) { return "<th>" + plan.name + "</th>"; }).join("") + "</tr>";
    var rows = COMPARE.map(function (row) {
      return "<tr><td>" + row[0] + "</td>" + row[1].map(function (value) {
        return '<td class="plan-compare__cell">' + cell(value) + "</td>";
      }).join("") + "</tr>";
    }).join("");
    return '<div class="card plan-table-card"><div class="table-wrap"><table class="table plan-compare">' +
      "<thead>" + head + "</thead><tbody>" + rows + "</tbody></table></div></div>";
  }

  function chooser() {
    var questions = QUESTIONS.map(function (question) {
      var options = question.options.map(function (option) {
        return '<label class="plan-choice"><input type="radio" name="' + question.id + '" value="' + option.value +
          '"><span>' + option.text + "</span></label>";
      }).join("");
      return '<fieldset class="plan-question"><legend>' + question.label + '</legend><div class="plan-choices">' +
        options + "</div></fieldset>";
    }).join("");
    return '<div class="card plan-chooser"><form class="plan-chooser__form" novalidate>' + questions + "</form>" +
      '<div class="plan-result" aria-live="polite"><p class="muted">Answer both questions to see which plan suits you.</p></div></div>';
  }

  function recommendation(answers) {
    var plan;
    if (answers.size === "team") plan = PLANS[2];
    else if (answers.factors === "yes") plan = PLANS[1];
    else plan = PLANS[0];
    var note = plan.id === "individual" ? "" :
      '<p class="plan-result__note">Factor-wise analysis is in development. Until it is released, its documents are not yet produced.</p>';
    return '<span class="pill pill--progress">Suggested plan</span><h3>' + plan.name + "</h3>" +
      "<p>" + plan.reason + "</p>" + note;
  }

  function bindChooser(container) {
    var form = container.querySelector(".plan-chooser__form");
    if (!form) return;
    form.addEventListener("change", function () {
      var answers = {};
      QUESTIONS.forEach(function (question) {
        var checked = form.querySelector('input[name="' + question.id + '"]:checked');
        if (checked) answers[question.id] = checked.value;
      });
      var result = container.querySelector(".plan-result");
      result.innerHTML = Object.keys(answers).length === QUESTIONS.length
        ? recommendation(answers)
        : '<p class="muted">Answer both questions to see which plan suits you.</p>';
    });
  }

  /* Renders the plan cards, the comparison and the chooser into container. mode: "site" or "workspace". */
  function renderAll(container, options) {
    var mode = (options && options.mode) || "site";
    container.innerHTML =
      '<section class="plan-section"><div class="section-head"><span class="eyebrow">Plans</span>' +
      "<h2>Three plans, one tender analysis process.</h2>" +
      '<p class="lead">Every plan uses the same pre-tender and tender analysis. The plans differ in how many people can use the workspace and how far the analysis goes.</p></div>' +
      '<div class="plan-grid">' + PLANS.map(function (plan) { return planCard(plan, mode); }).join("") + "</div>" +
      '<p class="plan-note">Factor-wise analysis is on hold and is shown as in development. It is not yet available on any plan.</p></section>' +
      '<section class="plan-section"><div class="section-head"><span class="eyebrow">Compare</span><h2>What each plan includes.</h2></div>' +
      compareTable() + "</section>" +
      '<section class="plan-section"><div class="section-head"><span class="eyebrow">Choose</span><h2>Which plan suits you?</h2>' +
      '<p class="lead">Answer two questions and we will suggest a plan and explain why.</p></div>' +
      chooser() + "</section>";
    bindChooser(container);
  }

  window.AreconPlans = { renderAll: renderAll, PLANS: PLANS };
})();
