/* Motion for the public pages: scroll progress, reveal on scroll, counters, parallax, card spotlight,
   the looping hero demo and the storytelling panel. Ported from the previous site.js behaviour.
   These effects work on elements by their data attributes, so the markup stays the same. */
import { useEffect } from "react";

const reduceMotion = (): boolean => window.matchMedia("(prefers-reduced-motion: reduce)").matches;
const finePointer = (): boolean => window.matchMedia("(pointer: fine)").matches;

function setupProgress(): () => void {
  const bar = document.getElementById("progress");
  if (!bar) return () => undefined;
  const update = () => {
    const max = document.documentElement.scrollHeight - window.innerHeight;
    const ratio = max > 0 ? window.scrollY / max : 0;
    bar.style.transform = `scaleX(${Math.min(1, Math.max(0, ratio)).toFixed(4)})`;
  };
  update();
  window.addEventListener("scroll", update, { passive: true });
  window.addEventListener("resize", update);
  return () => {
    window.removeEventListener("scroll", update);
    window.removeEventListener("resize", update);
  };
}

/* Children of [data-stagger] reveal one after another. */
function setupStagger(): void {
  document.querySelectorAll<HTMLElement>("[data-stagger]").forEach((group) => {
    Array.from(group.children).forEach((child, index) => {
      const element = child as HTMLElement;
      element.setAttribute("data-reveal", element.getAttribute("data-reveal") ?? "");
      element.style.setProperty("--d", `${index * 110}ms`);
    });
  });
}

function setupReveal(): () => void {
  const items = document.querySelectorAll<HTMLElement>("[data-reveal]");
  if (!items.length) return () => undefined;
  if (reduceMotion() || !("IntersectionObserver" in window)) {
    items.forEach((element) => element.classList.add("is-revealed"));
    return () => undefined;
  }
  const observer = new IntersectionObserver(
    (entries) => {
      entries.forEach((entry) => {
        if (entry.isIntersecting) {
          entry.target.classList.add("is-revealed");
          observer.unobserve(entry.target);
        }
      });
    },
    { threshold: 0.14, rootMargin: "0px 0px -6% 0px" },
  );
  items.forEach((element) => observer.observe(element));
  return () => observer.disconnect();
}

function animateCount(element: HTMLElement): void {
  const raw = element.getAttribute("data-count") ?? "0";
  const target = parseFloat(raw);
  const suffix = element.getAttribute("data-suffix") ?? "";
  const decimals = (raw.split(".")[1] ?? "").length;
  if (reduceMotion()) {
    element.textContent = target.toFixed(decimals) + suffix;
    return;
  }
  let start: number | null = null;
  const duration = 1400;
  const step = (timestamp: number) => {
    if (start === null) start = timestamp;
    const t = Math.min(1, (timestamp - start) / duration);
    const eased = 1 - Math.pow(1 - t, 3);
    element.textContent = (target * eased).toFixed(decimals) + suffix;
    if (t < 1) requestAnimationFrame(step);
  };
  requestAnimationFrame(step);
}

function setupCounters(): () => void {
  const counters = document.querySelectorAll<HTMLElement>("[data-count]");
  if (!counters.length) return () => undefined;
  if (!("IntersectionObserver" in window)) {
    counters.forEach(animateCount);
    return () => undefined;
  }
  const observer = new IntersectionObserver(
    (entries) => {
      entries.forEach((entry) => {
        if (entry.isIntersecting) {
          animateCount(entry.target as HTMLElement);
          observer.unobserve(entry.target);
        }
      });
    },
    { threshold: 0.6 },
  );
  counters.forEach((element) => observer.observe(element));
  return () => observer.disconnect();
}

function setupParallax(): () => void {
  const layers = document.querySelectorAll<HTMLElement>("[data-parallax]");
  if (!layers.length || reduceMotion()) return () => undefined;
  let ticking = false;
  const update = () => {
    const y = window.scrollY;
    layers.forEach((layer) => {
      const speed = parseFloat(layer.getAttribute("data-parallax") ?? "") || 0.1;
      layer.style.transform = `translate3d(0,${(y * speed * -1).toFixed(1)}px,0)`;
    });
    ticking = false;
  };
  const onScroll = () => {
    if (!ticking) {
      requestAnimationFrame(update);
      ticking = true;
    }
  };
  window.addEventListener("scroll", onScroll, { passive: true });
  update();
  return () => window.removeEventListener("scroll", onScroll);
}

function setupSpotlight(): () => void {
  if (!finePointer() || reduceMotion()) return () => undefined;
  const cards = Array.from(document.querySelectorAll<HTMLElement>(".card"));
  const handlers = cards.map((card) => {
    const handler = (event: PointerEvent) => {
      const rect = card.getBoundingClientRect();
      card.style.setProperty("--mx", `${event.clientX - rect.left}px`);
      card.style.setProperty("--my", `${event.clientY - rect.top}px`);
    };
    card.addEventListener("pointermove", handler);
    return { card, handler };
  });
  return () => handlers.forEach(({ card, handler }) => card.removeEventListener("pointermove", handler));
}

/* Hero demo: the pipeline steps and answers animate in a loop. */
function playDemo(root: HTMLElement): () => void {
  const steps = Array.from(root.querySelectorAll<HTMLElement>(".live-step"));
  const answers = Array.from(root.querySelectorAll<HTMLElement>(".answer"));
  const timers: number[] = [];
  const later = (ms: number, fn: () => void) => {
    timers.push(window.setTimeout(fn, ms));
  };

  const reset = () => {
    steps.forEach((step) => step.classList.remove("is-on", "is-active", "is-done"));
    answers.forEach((answer) => answer.classList.remove("is-in"));
    root.querySelectorAll(".live-step__meta").forEach((meta) => {
      meta.textContent = "";
    });
  };

  const run = () => {
    reset();
    let t = 300;
    steps.forEach((step) => {
      later(t, () => step.classList.add("is-on", "is-active"));
      later(t + 900, () => {
        step.classList.remove("is-active");
        step.classList.add("is-done");
        const meta = step.querySelector(".live-step__meta");
        if (meta) meta.textContent = "done";
      });
      t += 1100;
    });
    answers.forEach((answer) => {
      later(t, () => answer.classList.add("is-in"));
      t += 420;
    });
    later(t + 4200, run);
  };

  if (reduceMotion()) {
    steps.forEach((step) => step.classList.add("is-on", "is-done"));
    answers.forEach((answer) => answer.classList.add("is-in"));
    return () => undefined;
  }
  run();
  return () => timers.forEach((timer) => window.clearTimeout(timer));
}

/* Storytelling: the sticky panel follows the step that is in the reading zone. */
function setupStory(): () => void {
  const story = document.querySelector<HTMLElement>("[data-story]");
  if (!story) return () => undefined;
  const steps = Array.from(story.querySelectorAll<HTMLElement>("[data-step]"));
  const panels = Array.from(story.querySelectorAll<HTMLElement>("[data-panel]"));
  const dots = Array.from(story.querySelectorAll<HTMLElement>(".story-progress i"));

  const activate = (index: number) => {
    steps.forEach((step, i) => step.classList.toggle("is-active", i === index));
    panels.forEach((panel, i) => panel.classList.toggle("is-active", i === index));
    dots.forEach((dot, i) => dot.classList.toggle("is-active", i === index));
  };

  activate(0);
  if (!("IntersectionObserver" in window) || reduceMotion()) return () => undefined;
  const observer = new IntersectionObserver(
    (entries) => {
      entries.forEach((entry) => {
        if (entry.isIntersecting) {
          activate(parseInt(entry.target.getAttribute("data-step") ?? "0", 10));
        }
      });
    },
    { rootMargin: "-42% 0px -42% 0px", threshold: 0 },
  );
  steps.forEach((step) => observer.observe(step));
  return () => observer.disconnect();
}

/** Starts every public-page effect and returns the function that stops them. */
export function startSiteEffects(): () => void {
  const cleanups: Array<() => void> = [];
  cleanups.push(setupProgress());
  setupStagger();
  cleanups.push(setupReveal());
  cleanups.push(setupCounters());
  cleanups.push(setupParallax());
  cleanups.push(setupSpotlight());
  const demoStops = Array.from(document.querySelectorAll<HTMLElement>("[data-demo]")).map(playDemo);
  cleanups.push(...demoStops);
  cleanups.push(setupStory());
  return () => cleanups.forEach((stop) => stop());
}

/** Runs the public-page effects after the page has rendered. */
export function useSiteEffects(): void {
  useEffect(() => startSiteEffects(), []);
}
