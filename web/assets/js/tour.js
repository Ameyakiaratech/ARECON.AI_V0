/* Arecon workspace: guided product tour.
   Starts once for each sign-in (the session token's issue time identifies the sign-in). Each step opens the page it
   describes and points at the relevant control. Users can move forward and back, skip at any time, or replay the
   tour from the sidebar. Depends on api.js (window.Arecon) and is loaded only by app.html. */
(function () {
  "use strict";

  var A = window.Arecon;

  // Each step: the page to show, the element to point at (optional), and who should see it (optional roles).
  var STEPS = [
    {
      route: "#/start",
      title: "Welcome to Arecon",
      body: "This short tour explains each part of the workspace and what it is for. It takes about two minutes. You can skip it at any time, and replay it from the sidebar."
    },
    {
      route: "#/start",
      target: ".ws-start",
      title: "Choose how to begin",
      body: "Start a pre-tender analysis to screen a tender before you buy it. Start a tender analysis once you have decided to take part and have the tender pack."
    },
    {
      route: "#/tenders",
      target: "[data-route=\"tenders\"]",
      title: "Tender Pack analysis",
      body: "Every tender pack you analyse appears here with its current stage. Open a tender to follow its progress, review flagged answers and download the approved report."
    },
    {
      route: "#/tenders",
      target: "a[href=\"#/new\"]",
      title: "Start a new analysis",
      body: "Upload a tender pack: the notice, conditions, bill of quantities and drawings. Each file is checked for type and malware, then encrypted before it is stored.",
      roles: ["analyst", "admin"]
    },
    {
      route: "#/pretender",
      target: "[data-route=\"pretender\"]",
      title: "Pre-tender screening",
      body: "Screen a tender before you commit to buying it. Upload the public documents to get a one-page snapshot of eligibility, location, estimated cost, scope and risk, with the source of each figure. The decision to participate is recorded here."
    },
    {
      route: "#/bid-query",
      target: "[data-route=\"bid-query\"]",
      title: "Bid query",
      body: "Prepare pre-bid queries for the client. Complete the contractor query form and download the workbook in the standard format. Every download is a new file."
    },
    {
      route: "#/review",
      target: "[data-route=\"review\"]",
      title: "Review queue",
      body: "Reviewers check each flagged answer beside its source page, then confirm, correct or exclude it. Approval releases the report.",
      roles: ["reviewer", "admin"]
    },
    {
      route: "#/subscription",
      target: "[data-route=\"subscription\"]",
      title: "Subscription",
      body: "Compare the Individual, Individual Plus and Teams plans, and see which one suits your bid team."
    },
    {
      target: ".app__user",
      title: "Your account",
      body: "This shows who is signed in. Use Sign out when you have finished. You can replay this tour at any time with the Product tour button above it."
    },
    {
      title: "You are ready",
      body: "Start with a tender pack, or screen a tender before you buy it. Each page explains its own steps as you work."
    }
  ];

  var TIMEOUT_MS = 3000;
  var session = { active: false, steps: [], index: 0, token: 0, els: null };

  function claimsOf() {
    try {
      return A.session.claims(A.session.getToken()) || {};
    } catch (e) {
      return {};
    }
  }

  function storageKey() {
    var claims = claimsOf();
    return "arecon.tour.done:" + (claims.iat ? String(claims.iat) : "anonymous");
  }

  function hasFinished() {
    try {
      return sessionStorage.getItem(storageKey()) === "1";
    } catch (e) {
      return false;
    }
  }

  function markFinished() {
    try {
      sessionStorage.setItem(storageKey(), "1");
    } catch (e) {
      /* storage unavailable: the tour may show again, which is acceptable */
    }
  }

  function stepsForRole() {
    var role = claimsOf().role;
    return STEPS.filter(function (step) {
      return !step.roles || step.roles.indexOf(role) !== -1;
    });
  }

  /* ---------- Elements ----------------------------------------------------------- */

  function build() {
    var wrap = document.createElement("div");
    wrap.className = "tour";
    wrap.setAttribute("role", "presentation");
    wrap.innerHTML =
      '<div class="tour__backdrop" data-tour-backdrop></div>' +
      '<div class="tour__spot" data-tour-spot hidden></div>' +
      '<section class="tour__card" role="dialog" aria-modal="true" aria-labelledby="tour-title" aria-describedby="tour-body">' +
      '<p class="tour__progress" data-tour-progress></p>' +
      '<h2 class="tour__title" id="tour-title" data-tour-title></h2>' +
      '<p class="tour__body" id="tour-body" data-tour-body></p>' +
      '<div class="tour__dots" data-tour-dots aria-hidden="true"></div>' +
      '<div class="tour__actions">' +
      '<button type="button" class="tour__skip" data-tour-skip>Skip tour</button>' +
      '<div class="tour__nav">' +
      '<button type="button" class="btn btn--ghost btn--sm" data-tour-back>Back</button>' +
      '<button type="button" class="btn btn--primary btn--sm" data-tour-next>Next</button>' +
      "</div></div></section>";
    document.body.appendChild(wrap);
    session.els = {
      wrap: wrap,
      backdrop: wrap.querySelector("[data-tour-backdrop]"),
      spot: wrap.querySelector("[data-tour-spot]"),
      card: wrap.querySelector(".tour__card"),
      progress: wrap.querySelector("[data-tour-progress]"),
      title: wrap.querySelector("[data-tour-title]"),
      body: wrap.querySelector("[data-tour-body]"),
      dots: wrap.querySelector("[data-tour-dots]"),
      back: wrap.querySelector("[data-tour-back]"),
      next: wrap.querySelector("[data-tour-next]"),
      skip: wrap.querySelector("[data-tour-skip]")
    };
    session.els.back.addEventListener("click", back);
    session.els.next.addEventListener("click", forward);
    session.els.skip.addEventListener("click", finish);
  }

  function destroy() {
    if (session.els) session.els.wrap.remove();
    session.els = null;
  }

  /* ---------- Navigation through the steps ----------------------------------------- */

  function waitFor(selector, done) {
    var started = Date.now();
    var token = session.token;
    (function poll() {
      if (token !== session.token) return; // a newer step has started
      var el = selector ? document.querySelector(selector) : null;
      if (el && el.offsetParent !== null) return done(el);
      if (!selector || Date.now() - started > TIMEOUT_MS) return done(null);
      window.setTimeout(poll, 100);
    })();
  }

  function show(index) {
    if (index >= session.steps.length) return finish();
    session.index = index;
    session.token += 1;
    var step = session.steps[index];
    var els = session.els;
    var last = index === session.steps.length - 1;

    els.progress.textContent = "Step " + (index + 1) + " of " + session.steps.length;
    els.title.textContent = step.title;
    els.body.textContent = step.body;
    els.back.hidden = index === 0;
    els.next.textContent = last ? "Finish" : "Next";
    els.dots.innerHTML = session.steps
      .map(function (_, i) { return '<span class="tour__dot' + (i === index ? " is-active" : "") + (i < index ? " is-done" : "") + '"></span>'; })
      .join("");

    if (step.route && window.location.hash !== step.route) {
      window.location.hash = step.route;
    }
    // Wait for the page to render, then point at the target (or centre the card when there is none).
    waitFor(step.target, function (el) {
      if (!session.active) return;
      place(el);
      els.next.focus();
    });
  }

  function place(el) {
    var els = session.els;
    if (!el) {
      els.spot.hidden = true;
      els.backdrop.hidden = false;
      els.card.classList.add("is-centred");
      els.card.style.top = "";
      els.card.style.left = "";
      return;
    }
    el.scrollIntoView({ block: "center", inline: "nearest" });
    window.requestAnimationFrame(function () {
      var rect = el.getBoundingClientRect();
      var pad = 6;
      els.backdrop.hidden = true;
      els.spot.hidden = false;
      els.spot.style.top = rect.top - pad + "px";
      els.spot.style.left = rect.left - pad + "px";
      els.spot.style.width = rect.width + pad * 2 + "px";
      els.spot.style.height = rect.height + pad * 2 + "px";
      els.card.classList.remove("is-centred");
      positionCard(rect);
    });
  }

  function positionCard(rect) {
    var els = session.els;
    var card = els.card;
    var margin = 16;
    var width = card.offsetWidth || 360;
    var height = card.offsetHeight || 220;
    var vw = window.innerWidth;
    var vh = window.innerHeight;

    if (vw < 640) {
      card.classList.add("is-sheet");
      card.style.top = "";
      card.style.left = "";
      return;
    }
    card.classList.remove("is-sheet");

    var left = Math.min(Math.max(rect.left, margin), vw - width - margin);
    var top;
    if (rect.bottom + height + margin * 2 < vh) {
      top = rect.bottom + margin;
    } else if (rect.top - height - margin > 0) {
      top = rect.top - height - margin;
    } else {
      top = Math.max(margin, vh - height - margin);
      left = Math.min(Math.max(rect.right + margin, margin), vw - width - margin);
    }
    card.style.top = Math.round(top) + "px";
    card.style.left = Math.round(left) + "px";
  }

  function reposition() {
    if (!session.active || !session.els) return;
    var step = session.steps[session.index];
    if (!step || !step.target) return;
    var el = document.querySelector(step.target);
    if (el && el.offsetParent !== null) {
      var rect = el.getBoundingClientRect();
      var pad = 6;
      session.els.spot.style.top = rect.top - pad + "px";
      session.els.spot.style.left = rect.left - pad + "px";
      session.els.spot.style.width = rect.width + pad * 2 + "px";
      session.els.spot.style.height = rect.height + pad * 2 + "px";
      positionCard(rect);
    }
  }

  function forward() {
    if (session.index >= session.steps.length - 1) return finish();
    show(session.index + 1);
  }

  function back() {
    if (session.index > 0) show(session.index - 1);
  }

  function finish() {
    if (!session.active) return;
    session.active = false;
    session.token += 1;
    markFinished();
    destroy();
    detach();
  }

  function onKey(event) {
    if (!session.active) return;
    if (event.key === "Escape") {
      event.preventDefault();
      finish();
    } else if (event.key === "ArrowRight" || event.key === "Enter") {
      if (document.activeElement && document.activeElement.tagName === "BUTTON" && event.key === "Enter") return;
      event.preventDefault();
      forward();
    } else if (event.key === "ArrowLeft") {
      event.preventDefault();
      back();
    }
  }

  function attach() {
    window.addEventListener("resize", reposition);
    window.addEventListener("scroll", reposition, { passive: true });
    document.addEventListener("keydown", onKey);
  }

  function detach() {
    window.removeEventListener("resize", reposition);
    window.removeEventListener("scroll", reposition);
    document.removeEventListener("keydown", onKey);
  }

  /* Starts the tour. Automatic starts happen once per sign-in; the sidebar button always starts it. */
  function start(force) {
    if (session.active || !A.session.getToken()) return;
    if (!force && hasFinished()) return;
    var steps = stepsForRole();
    if (!steps.length) return;
    session.steps = steps;
    session.active = true;
    build();
    attach();
    show(0);
  }

  document.addEventListener("DOMContentLoaded", function () {
    var replay = document.getElementById("startTour");
    if (replay) replay.addEventListener("click", function () { start(true); });
    // Let the workspace render its first screen before the tour begins.
    window.setTimeout(function () { start(false); }, 900);
  });

  window.AreconTour = { start: start };
})();
