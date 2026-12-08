/* Security page: how AI is used on tenders, in plain words, and what keeps it under control. */
import { useSiteEffects } from "../../shared/site/siteEffects";
import { SiteFooter } from "../../shared/site/SiteFooter";
import { SiteHeader } from "../../shared/site/SiteHeader";
import { AccessSection } from "./AccessSection";
import { PlainAnswers } from "./PlainAnswers";
import { ThreatsSection } from "./ThreatsSection";
import { TrustPath } from "./TrustPath";

/* Hero visual: the security artwork, with the SAFE wordmark and the "Your data. Our priority." line built into the image. */
function SafeVisual() {
  return (
    <figure className="sc-visual">
      <img
        className="sc-visual__img"
        src="/assets/img/security/security-hero.webp"
        alt="A steel shield with a padlock and a check mark, beside the word SAFE: Your data. Our priority."
        width="1672"
        height="941"
        loading="eager"
      />
    </figure>
  );
}

export function SecurityPage() {
  useSiteEffects();

  return (
    <div className="sc-page">
      <SiteHeader active="security" />
      <main>
        <section className="sc-hero" aria-labelledby="sc-hero-title">
          <div className="container sc-hero__grid">
            <div className="sc-hero__copy">
              <span className="sc-eyebrow">Security and trust</span>
              <h1 id="sc-hero-title">
                AI that reads like an analyst, and <span className="sc-hero__hl">shows its proof</span> for every line.
              </h1>
              <p className="sc-hero__lead">
                Here is how Arecon uses AI on your tenders, what it can and cannot touch, and the checks that stand
                between a model&rsquo;s answer and your bid.
              </p>
            </div>
            <SafeVisual />
          </div>
        </section>

        <PlainAnswers />
        <TrustPath />
        <ThreatsSection />
        <AccessSection />

        <section className="sc-limit" aria-labelledby="sc-limit-title">
          <div className="container">
            <div className="sc-limit__card" data-reveal>
              <span className="sc-eyebrow" id="sc-limit-title">
                An honest limit
              </span>
              <p>
                No model is always right. Unproven answers are caught by checks, retried once, then shown as &ldquo;not
                found&rdquo;. Every fact carries a page citation, so a reviewer can check it against the source.
              </p>
            </div>
          </div>
        </section>

        <section className="sc-chapters">
          <div className="container sc-chapters__nav">
            <a href="/workflow.html">
              <span>&larr; Previous</span>
              <strong>How it works</strong>
            </a>
            <a href="/subscription.html">
              <span>Next &rarr;</span>
              <strong>Subscriptions</strong>
            </a>
          </div>
        </section>
      </main>
      <SiteFooter />
    </div>
  );
}
