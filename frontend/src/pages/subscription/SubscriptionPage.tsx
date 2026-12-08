/* Subscriptions page: three colour-coded tiers, the comparison, the plan chooser and the pricing note.
   Plan content comes from plans.data.ts, the same source the workspace uses. */
import type { CSSProperties } from "react";
import { useSiteEffects } from "../../shared/site/siteEffects";
import { SiteFooter } from "../../shared/site/SiteFooter";
import { SiteHeader } from "../../shared/site/SiteHeader";
import { Chooser, CompareTable } from "../../shared/plans/PlansSection";
import { PLANS, type Plan } from "../../shared/plans/plans.data";
import { SubscriptionHero } from "./SubscriptionHero";

/* Each tier has its own colour: Basic in sky, Professional in amber, Enterprise in teal. */
const TIER_TONE: Record<Plan["id"], string> = {
  individual: "sky",
  "individual-plus": "amber",
  teams: "teal",
};

function CheckIcon() {
  return (
    <svg viewBox="0 0 24 24" width="12" height="12" fill="none" stroke="currentColor" strokeWidth={3} strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      <path d="M5 12l5 5 9-10" />
    </svg>
  );
}

function TierCard({ plan, index }: { plan: Plan; index: number }) {
  return (
    <article
      className={`sb-tier sb-tier--${TIER_TONE[plan.id]}`}
      data-plan={plan.id}
      aria-labelledby={`sb-tier-${plan.id}`}
      data-reveal
      style={{ "--d": `${index * 0.1}s` } as CSSProperties}
    >
      <header className="sb-tier__head">
        <span className="sb-tier__step">{String(index + 1).padStart(2, "0")}</span>
        <h2 id={`sb-tier-${plan.id}`}>{plan.name}</h2>
        <p className="sb-tier__seats">{plan.seats}</p>
      </header>
      <p className="sb-tier__summary">{plan.summary}</p>
      <ul className="sb-tier__list">
        {plan.features.map((feature) => (
          <li key={feature.text}>
            <span className="sb-check" aria-hidden="true">
              <CheckIcon />
            </span>
            <span>
              {feature.text}
              {feature.soon ? <span className="sb-soon">In development</span> : null}
            </span>
          </li>
        ))}
      </ul>
      <a className="sb-tier__cta" href="/login.html">
        Sign in to get started
      </a>
    </article>
  );
}

function SubscriptionChapterNav() {
  return (
    <nav className="sb-chapters__nav" aria-label="Previous and next page">
      <a href="/security.html">&larr; Security</a>
      <a href="/support.html">Support &rarr;</a>
    </nav>
  );
}

export function SubscriptionPage() {
  useSiteEffects();

  return (
    <div className="sb-page">
      <SiteHeader active="subscription" />
      <main>
        <SubscriptionHero />

        <section className="sb-tiers" aria-label="Plans">
          <div className="container sb-tiers__grid">
            {PLANS.map((plan, i) => (
              <TierCard key={plan.id} plan={plan} index={i} />
            ))}
          </div>
          <div className="container">
            <p className="sb-tiers__note">Pricing is confirmed per customer. Factor-wise analysis is in development.</p>
          </div>
        </section>

        <section className="sb-section" aria-labelledby="sb-compare-title">
          <div className="container">
            <div className="sb-section__head" data-reveal>
              <span className="sb-eyebrow">Compare</span>
              <h2 id="sb-compare-title">What each plan includes.</h2>
            </div>
            <div className="sb-compare" data-reveal>
              <CompareTable />
            </div>
          </div>
        </section>

        <section className="sb-section sb-section--choose" aria-labelledby="sb-choose-title">
          <div className="container">
            <div className="sb-section__head" data-reveal>
              <span className="sb-eyebrow">Choose</span>
              <h2 id="sb-choose-title">Which plan suits you?</h2>
              <p>Answer two questions and we will suggest a plan and explain why.</p>
            </div>
            <Chooser />
          </div>
        </section>

        <section className="sb-chapters">
          <div className="container">
            <SubscriptionChapterNav />
          </div>
        </section>
      </main>
      <SiteFooter />
    </div>
  );
}
