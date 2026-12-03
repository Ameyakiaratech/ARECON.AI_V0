/* Arecon Tender Analysis - site shell and motion.
   One header and footer are injected here so navigation is defined in a single place. */
(function () {
  "use strict";

  var reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  var finePointer = window.matchMedia("(pointer: fine)").matches;

  var HEADER = [
    '<header class="site-header" id="siteHeader">',
    '  <div class="container nav">',
    '    <a href="/" class="brand" aria-label="Arecon Tender Analysis home">',
    '      <span class="brand__mark">A</span>',
    '      <span class="brand__name">ARECON.ai<small>Architecture . Engineering . Construction</small></span>',
    "    </a>",
    '    <nav class="nav__links" aria-label="Primary">',
    '      <a class="nav__link" data-nav="platform" href="/platform.html">Platform</a>',
    '      <div class="nav__dropdown">',
    '        <button class="nav__link" data-nav="features" aria-haspopup="true" aria-expanded="false">Features</button>',
    '        <div class="nav__menu" role="menu">',
    '          <a href="/features/question-bank.html" role="menuitem"><strong>Question bank</strong><span>Locked, versioned question sets</span></a>',
    '          <a href="/features/grounded-answers.html" role="menuitem"><strong>Grounded answers</strong><span>Every fact checked against its source</span></a>',
    '          <a href="/features/review.html" role="menuitem"><strong>Human review</strong><span>Gate 4 with source pages beside each answer</span></a>',
    '          <a href="/features/reports.html" role="menuitem"><strong>Reports &amp; outputs</strong><span>Branded PDF, DOCX and analysis files</span></a>',
    "        </div>",
    "      </div>",
    '      <a class="nav__link" data-nav="workflow" href="/workflow.html">How it works</a>',
    '      <a class="nav__link" data-nav="security" href="/security.html">Security</a>',
    '      <a class="nav__link" data-nav="subscription" href="/subscription.html">Subscriptions</a>',
    '      <a class="nav__link nav__link--m" href="/login.html">Sign in</a>',
    "    </nav>",
    '    <div class="nav__cta">',
    '      <a class="btn btn--ghost btn--sm" href="/login.html">Sign in</a>',
    '      <a class="btn btn--primary btn--sm" href="/login.html">Start tender analysis</a>',
    '      <button class="nav__toggle" id="navToggle" aria-label="Open menu" aria-expanded="false"><span></span></button>',
    "    </div>",
    "  </div>",
    "</header>",
    '<div class="progress" id="progress" aria-hidden="true"></div>'
  ].join("\n");

  var FOOTER = [
    '<footer class="site-footer">',
    '  <div class="container">',
    '    <div class="footer__grid">',
    "      <div>",
    '        <a href="/" class="brand"><span class="brand__mark">A</span><span class="brand__name">ARECON.ai<small>Architecture . Engineering . Construction</small></span></a>',
    '        <p class="small muted" style="margin-top:18px;max-width:34ch">Grounded, auditable tender analysis.</p>',
    "      </div>",
    "      <div><h4>Product</h4>",
    '        <a href="/platform.html">Platform</a><a href="/workflow.html">How it works</a><a href="/security.html">Security</a><a href="/subscription.html">Subscription plans</a>',
    "      </div>",
    "      <div><h4>Features</h4>",
    '        <a href="/features/question-bank.html">Question bank</a><a href="/features/grounded-answers.html">Grounded answers</a><a href="/features/review.html">Human review</a><a href="/features/reports.html">Reports &amp; outputs</a>',
    "      </div>",
    "      <div><h4>Workspace</h4>",
    '        <a href="/login.html">Sign in</a><a href="/app.html">Tender workspace</a><a href="/docs">API documentation</a>',
    "      </div>",
    "    </div>",
    '    <div class="footer__legal">',
    "      <span>&copy; " + new Date().getFullYear() + " Kiaratech Solutions. All rights reserved.</span>",
    '      <span>Strictly confidential analysis platform</span>',
    "    </div>",
    "  </div>",
    "</footer>"
  ].join("\n");

  function injectShell() {
    var headerSlot = document.getElementById("site-header");
    var footerSlot = document.getElementById("site-footer");
    if (headerSlot) headerSlot.outerHTML = HEADER;
    if (footerSlot) footerSlot.outerHTML = FOOTER;
  }

  function setActiveNav() {
    var page = document.body.getAttribute("data-page");
    if (!page) return;
    var key = page.indexOf("feature") === 0 ? "features" : page;
    var link = document.querySelector('[data-nav="' + key + '"]');
    if (link) link.setAttribute("aria-current", "page");
  }

  function setupHeader() {
    var header = document.getElementById("siteHeader");
    var toggle = document.getElementById("navToggle");
    var onScroll = function () {
      header.classList.toggle("is-scrolled", window.scrollY > 8);
    };
    onScroll();
    window.addEventListener("scroll", onScroll, { passive: true });
    if (toggle) {
      toggle.addEventListener("click", function () {
        var open = header.classList.toggle("is-open");
        toggle.setAttribute("aria-expanded", String(open));
        toggle.setAttribute("aria-label", open ? "Close menu" : "Open menu");
      });
    }
    var dropdown = document.querySelector(".nav__dropdown > button");
    if (dropdown) {
      dropdown.addEventListener("click", function () {
        var expanded = dropdown.getAttribute("aria-expanded") === "true";
        dropdown.setAttribute("aria-expanded", String(!expanded));
      });
    }
  }

  function setupProgress() {
    var bar = document.getElementById("progress");
    if (!bar) return;
    var update = function () {
      var max = document.documentElement.scrollHeight - window.innerHeight;
      var ratio = max > 0 ? window.scrollY / max : 0;
      bar.style.transform = "scaleX(" + Math.min(1, Math.max(0, ratio)).toFixed(4) + ")";
    };
    update();
    window.addEventListener("scroll", update, { passive: true });
    window.addEventListener("resize", update);
  }

  function setupStagger() {
    document.querySelectorAll("[data-stagger]").forEach(function (group) {
      Array.prototype.forEach.call(group.children, function (child, index) {
        child.setAttribute("data-reveal", child.getAttribute("data-reveal") || "");
        child.style.setProperty("--d", index * 110 + "ms");
      });
    });
  }

  function setupReveal() {
    var items = document.querySelectorAll("[data-reveal]");
    if (!items.length) return;
    if (reduceMotion || !("IntersectionObserver" in window)) {
      items.forEach(function (el) { el.classList.add("is-revealed"); });
      return;
    }
    var observer = new IntersectionObserver(function (entries) {
      entries.forEach(function (entry) {
        if (entry.isIntersecting) {
          entry.target.classList.add("is-revealed");
          observer.unobserve(entry.target);
        }
      });
    }, { threshold: 0.14, rootMargin: "0px 0px -6% 0px" });
    items.forEach(function (el) { observer.observe(el); });
  }

  function animateCount(el) {
    var target = parseFloat(el.getAttribute("data-count"));
    var suffix = el.getAttribute("data-suffix") || "";
    var decimals = (el.getAttribute("data-count").split(".")[1] || "").length;
    if (reduceMotion) {
      el.textContent = target.toFixed(decimals) + suffix;
      return;
    }
    var start = null;
    var duration = 1400;
    var step = function (ts) {
      if (start === null) start = ts;
      var t = Math.min(1, (ts - start) / duration);
      var eased = 1 - Math.pow(1 - t, 3);
      el.textContent = (target * eased).toFixed(decimals) + suffix;
      if (t < 1) requestAnimationFrame(step);
    };
    requestAnimationFrame(step);
  }

  function setupCounters() {
    var counters = document.querySelectorAll("[data-count]");
    if (!counters.length) return;
    if (!("IntersectionObserver" in window)) {
      counters.forEach(animateCount);
      return;
    }
    var observer = new IntersectionObserver(function (entries) {
      entries.forEach(function (entry) {
        if (entry.isIntersecting) {
          animateCount(entry.target);
          observer.unobserve(entry.target);
        }
      });
    }, { threshold: 0.6 });
    counters.forEach(function (el) { observer.observe(el); });
  }

  function setupParallax() {
    var layers = document.querySelectorAll("[data-parallax]");
    if (!layers.length || reduceMotion) return;
    var ticking = false;
    var update = function () {
      var y = window.scrollY;
      layers.forEach(function (layer) {
        var speed = parseFloat(layer.getAttribute("data-parallax")) || 0.1;
        layer.style.transform = "translate3d(0," + (y * speed * -1).toFixed(1) + "px,0)";
      });
      ticking = false;
    };
    window.addEventListener("scroll", function () {
      if (!ticking) {
        requestAnimationFrame(update);
        ticking = true;
      }
    }, { passive: true });
    update();
  }

  function setupSpotlight() {
    if (!finePointer || reduceMotion) return;
    document.querySelectorAll(".card").forEach(function (card) {
      card.addEventListener("pointermove", function (event) {
        var rect = card.getBoundingClientRect();
        card.style.setProperty("--mx", (event.clientX - rect.left) + "px");
        card.style.setProperty("--my", (event.clientY - rect.top) + "px");
      });
    });
  }

  /* Hero/live demo: steps and answers animate in a loop, as the pipeline would run. */
  function playDemo(root) {
    var steps = root.querySelectorAll(".live-step");
    var answers = root.querySelectorAll(".answer");
    var timers = [];
    var later = function (ms, fn) { timers.push(setTimeout(fn, ms)); };

    function reset() {
      steps.forEach(function (s) { s.classList.remove("is-on", "is-active", "is-done"); });
      answers.forEach(function (a) { a.classList.remove("is-in"); });
      var meta = root.querySelectorAll(".live-step__meta");
      meta.forEach(function (m) { m.textContent = ""; });
    }

    function run() {
      reset();
      var t = 300;
      steps.forEach(function (step, i) {
        later(t, function () { step.classList.add("is-on", "is-active"); });
        later(t + 900, function () {
          step.classList.remove("is-active");
          step.classList.add("is-done");
          var meta = step.querySelector(".live-step__meta");
          if (meta) meta.textContent = "done";
        });
        t += 1100;
      });
      answers.forEach(function (answer) {
        later(t, function () { answer.classList.add("is-in"); });
        t += 420;
      });
      later(t + 4200, run);
    }

    if (reduceMotion) {
      steps.forEach(function (s) { s.classList.add("is-on", "is-done"); });
      answers.forEach(function (a) { a.classList.add("is-in"); });
      return;
    }
    run();
  }

  /* Storytelling: the sticky panel follows the step that is in the reading zone. */
  function setupStory() {
    var story = document.querySelector("[data-story]");
    if (!story) return;
    var steps = story.querySelectorAll("[data-step]");
    var panels = story.querySelectorAll("[data-panel]");
    var dots = story.querySelectorAll(".story-progress i");

    function activate(index) {
      steps.forEach(function (s, i) { s.classList.toggle("is-active", i === index); });
      panels.forEach(function (p, i) { p.classList.toggle("is-active", i === index); });
      dots.forEach(function (d, i) { d.classList.toggle("is-active", i === index); });
    }

    if (!("IntersectionObserver" in window) || reduceMotion) {
      activate(0);
      return;
    }
    var observer = new IntersectionObserver(function (entries) {
      entries.forEach(function (entry) {
        if (entry.isIntersecting) {
          activate(parseInt(entry.target.getAttribute("data-step"), 10));
        }
      });
    }, { rootMargin: "-42% 0px -42% 0px", threshold: 0 });
    steps.forEach(function (s) { observer.observe(s); });
    activate(0);
  }

  function init() {
    injectShell();
    setActiveNav();
    setupHeader();
    setupProgress();
    setupStagger();
    setupReveal();
    setupCounters();
    setupParallax();
    setupSpotlight();
    document.querySelectorAll("[data-demo]").forEach(playDemo);
    setupStory();
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();
