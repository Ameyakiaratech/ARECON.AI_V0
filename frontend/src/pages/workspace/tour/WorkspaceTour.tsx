/* Guided product tour: a spotlight over the page, a card with the step, and Back, Next, Skip and keyboard control.
   It starts once per sign-in after the workspace has rendered, and the sidebar button replays it at any time.
   Behaviour, wording and the sessionStorage key follow the legacy tour.js. Visuals come from tour.css. */
import { useCallback, useEffect, useRef, useState, type CSSProperties } from "react";
import { getToken } from "../../../shared/session";
import { cardSizeOf, measureTarget, spotStyle, type TargetLayout } from "./tourGeometry";
import { stepsForRole, type TourStep } from "./tourSteps";
import { currentRole, hasFinishedTour, markTourFinished } from "./tourStorage";

const TARGET_TIMEOUT_MS = 3000;
const TARGET_POLL_MS = 100;
const START_DELAY_MS = 900;

interface ActiveTour {
  steps: TourStep[];
  index: number;
}

type Layout = { kind: "waiting" } | { kind: "centred" } | ({ kind: "target" } & TargetLayout);

interface WorkspaceTourProps {
  /** Increases each time the user asks to replay the tour from the sidebar. */
  replayRequest: number;
}

export function WorkspaceTour({ replayRequest }: WorkspaceTourProps) {
  const [tour, setTour] = useState<ActiveTour | null>(null);
  const [layout, setLayout] = useState<Layout>({ kind: "waiting" });
  const activeRef = useRef(false);
  const cardRef = useRef<HTMLElement | null>(null);
  const nextRef = useRef<HTMLButtonElement | null>(null);

  const finish = useCallback(() => {
    if (!activeRef.current) return;
    activeRef.current = false;
    markTourFinished();
    setTour(null);
    setLayout({ kind: "waiting" });
  }, []);

  /** Automatic starts (force false) happen once per sign-in. The sidebar button always starts it (force true). */
  const start = useCallback((force: boolean) => {
    if (activeRef.current || !getToken()) return;
    if (!force && hasFinishedTour()) return;
    const steps = stepsForRole(currentRole());
    if (steps.length === 0) return;
    activeRef.current = true;
    setTour({ steps, index: 0 });
  }, []);

  useEffect(() => {
    const timer = window.setTimeout(() => start(false), START_DELAY_MS);
    return () => window.clearTimeout(timer);
  }, [start]);

  useEffect(() => {
    if (replayRequest > 0) start(true);
  }, [replayRequest, start]);

  /* Shows the current step: opens its route, then waits for its target to appear (up to 3 seconds). */
  useEffect(() => {
    if (!tour) return undefined;
    const step = tour.steps[tour.index];
    if (step.route && window.location.hash !== step.route) window.location.hash = step.route;
    setLayout({ kind: "waiting" });

    let cancelled = false;
    let timer: number | undefined;
    const started = Date.now();

    const reveal = (element: HTMLElement) => {
      element.scrollIntoView({ block: "center", inline: "nearest" });
      window.requestAnimationFrame(() => {
        if (cancelled) return;
        setLayout({ kind: "target", ...measureTarget(element, cardSizeOf(cardRef.current)) });
        nextRef.current?.focus();
      });
    };

    const check = () => {
      if (cancelled) return;
      const element = step.target ? document.querySelector<HTMLElement>(step.target) : null;
      if (element && element.offsetParent !== null) {
        reveal(element);
        return;
      }
      if (!step.target || Date.now() - started > TARGET_TIMEOUT_MS) {
        setLayout({ kind: "centred" });
        nextRef.current?.focus();
        return;
      }
      timer = window.setTimeout(check, TARGET_POLL_MS);
    };
    check();

    return () => {
      cancelled = true;
      window.clearTimeout(timer);
    };
  }, [tour]);

  /* While a step with a target is shown, keep the spotlight on it when the page scrolls or resizes. */
  useEffect(() => {
    if (!tour) return undefined;
    const target = tour.steps[tour.index].target;
    if (!target) return undefined;
    const reposition = () => {
      const element = document.querySelector<HTMLElement>(target);
      if (element && element.offsetParent !== null) {
        setLayout({ kind: "target", ...measureTarget(element, cardSizeOf(cardRef.current)) });
      }
    };
    window.addEventListener("resize", reposition);
    window.addEventListener("scroll", reposition, { passive: true });
    return () => {
      window.removeEventListener("resize", reposition);
      window.removeEventListener("scroll", reposition);
    };
  }, [tour]);

  /* Escape finishes; Enter and ArrowRight go forward (Enter on a button is left to that button); ArrowLeft goes back. */
  useEffect(() => {
    if (!tour) return undefined;
    const last = tour.steps.length - 1;
    const handleKey = (event: KeyboardEvent) => {
      if (event.key === "Escape") {
        event.preventDefault();
        finish();
      } else if (event.key === "ArrowRight" || event.key === "Enter") {
        if (document.activeElement?.tagName === "BUTTON" && event.key === "Enter") return;
        event.preventDefault();
        if (tour.index >= last) finish();
        else setTour({ ...tour, index: tour.index + 1 });
      } else if (event.key === "ArrowLeft") {
        event.preventDefault();
        if (tour.index > 0) setTour({ ...tour, index: tour.index - 1 });
      }
    };
    document.addEventListener("keydown", handleKey);
    return () => document.removeEventListener("keydown", handleKey);
  }, [tour, finish]);

  if (!tour) return null;

  const step = tour.steps[tour.index];
  const isLast = tour.index === tour.steps.length - 1;
  const targetLayout = layout.kind === "target" ? layout : null;
  const placement = targetLayout?.card;
  const sheet = placement?.sheet === true;
  const cardStyle: CSSProperties | undefined =
    placement && !placement.sheet ? { top: placement.top, left: placement.left } : undefined;
  const cardClass = ["tour__card", layout.kind === "centred" ? "is-centred" : "", sheet ? "is-sheet" : ""]
    .filter(Boolean)
    .join(" ");

  const goBack = () => {
    if (tour.index > 0) setTour({ ...tour, index: tour.index - 1 });
  };
  const goForward = () => {
    if (isLast) finish();
    else setTour({ ...tour, index: tour.index + 1 });
  };

  return (
    <div className="tour" role="presentation">
      <div className="tour__backdrop" hidden={targetLayout !== null} />
      <div
        className="tour__spot"
        hidden={targetLayout === null}
        style={targetLayout ? spotStyle(targetLayout.rect) : undefined}
      />
      <section
        className={cardClass}
        role="dialog"
        aria-modal="true"
        aria-labelledby="tour-title"
        aria-describedby="tour-body"
        ref={cardRef}
        style={cardStyle}
      >
        <p className="tour__progress">{`Step ${tour.index + 1} of ${tour.steps.length}`}</p>
        <h2 className="tour__title" id="tour-title">
          {step.title}
        </h2>
        <p className="tour__body" id="tour-body">
          {step.body}
        </p>
        <div className="tour__dots" aria-hidden="true">
          {tour.steps.map((_, index) => {
            const dotClass = ["tour__dot", index === tour.index ? "is-active" : "", index < tour.index ? "is-done" : ""]
              .filter(Boolean)
              .join(" ");
            return <span key={index} className={dotClass} />;
          })}
        </div>
        <div className="tour__actions">
          <button type="button" className="tour__skip" onClick={finish}>
            Skip tour
          </button>
          <div className="tour__nav">
            <button type="button" className="btn btn--ghost btn--sm" hidden={tour.index === 0} onClick={goBack}>
              Back
            </button>
            <button type="button" className="btn btn--primary btn--sm" ref={nextRef} onClick={goForward}>
              {isLast ? "Finish" : "Next"}
            </button>
          </div>
        </div>
      </section>
    </div>
  );
}
