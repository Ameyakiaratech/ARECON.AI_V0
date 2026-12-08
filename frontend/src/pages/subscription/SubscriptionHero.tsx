/* Subscriptions page hero: the tagline on the left and the growth photograph on the right. */
export function SubscriptionHero() {
  return (
    <section className="sb-hero" aria-labelledby="sb-hero-title">
      <div className="container sb-hero__grid">
        <div>
          <span className="sb-eyebrow">Subscriptions</span>
          <h1 id="sb-hero-title">
            Choose Your Plan.
            <span className="sb-hero__tagline">Take Your Tender Intelligence Further.</span>
          </h1>
          <p className="sb-hero__lead">
            Every plan runs the same pre-tender and tender analysis. The plans differ in team size and in how far the
            analysis goes.
          </p>
        </div>
        <figure className="sb-hero__photo">
          <img src="/assets/img/subscription/growth.jpg" alt="Letter tiles spelling GROWTH beside a green leaf branch" width="2000" height="1125" />
        </figure>
      </div>
    </section>
  );
}
