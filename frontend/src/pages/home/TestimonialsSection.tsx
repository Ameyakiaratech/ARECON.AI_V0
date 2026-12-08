import { useEffect, useState, type CSSProperties } from "react";

/* FICTIONAL TESTIMONIALS. The names, roles, companies and quotes below are invented for the website design.
   Replace them with approved client quotes, names and photos before the page is published.
   The photos are the supplied images in /assets/img/testimonials. They are not the clients pictured. */
export interface Testimonial {
  quote: string;
  name: string;
  role: string;
  image: string;
}

export const TESTIMONIALS: Testimonial[] = [
  {
    quote:
      "Every figure in our bid pack now carries its page reference. Our reviewers stopped hunting for sources and started making decisions.",
    name: "Meera Iyer",
    role: "Bid Director, Harbourline Infrastructure",
    image: "/assets/img/testimonials/testimonial-1.jpg",
  },
  {
    quote:
      "The question bank turned weeks of reading into a review we could finish in days, and nothing leaves the team until a reviewer has signed it off.",
    name: "Daniel Okafor",
    role: "Head of Tendering, Crestmoor Building Group",
    image: "/assets/img/testimonials/testimonial-2.jpg",
  },
  {
    quote:
      "For the first time, our bid or no-bid decision had its reasons written down beside the numbers behind it.",
    name: "Sana Rahman",
    role: "Commercial Manager, Northgate Developments",
    image: "/assets/img/testimonials/testimonial-3.jpg",
  },
];

const AUTOPLAY_MS = 7000;

function ArrowIcon({ direction }: { direction: "left" | "right" }) {
  const d = direction === "left" ? "M19 12H5M11 6l-6 6 6 6" : "M5 12h14M13 6l6 6-6 6";
  return (
    <svg viewBox="0 0 24 24" width="28" height="28" aria-hidden="true" focusable="false">
      <path d={d} fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  );
}

export function TestimonialsSection() {
  const count = TESTIMONIALS.length;
  const [index, setIndex] = useState(0);
  // Autoplay starts only when the visitor has not asked for reduced motion.
  const [playing, setPlaying] = useState(
    () => !window.matchMedia("(prefers-reduced-motion: reduce)").matches,
  );

  const go = (next: number) => setIndex(((next % count) + count) % count);

  useEffect(() => {
    if (!playing) return;
    const timer = window.setTimeout(() => setIndex((current) => (current + 1) % count), AUTOPLAY_MS);
    return () => window.clearTimeout(timer);
  }, [index, playing, count]);

  return (
    <section className="tm-quotes" id="testimonials" aria-labelledby="testimonials-title" aria-roledescription="carousel">
      <div className="container tm-quotes__head" data-reveal>
        <span className="tm-quotes__eyebrow">Testimonials</span>
        <h2 id="testimonials-title" className="tm-quotes__title">
          Bid teams who cannot afford a missed clause.
        </h2>
      </div>

      <div className="tm-quotes__viewport">
        <div className="tm-quotes__track" style={{ "--i": index } as CSSProperties} aria-live={playing ? "off" : "polite"}>
          {TESTIMONIALS.map((item, i) => {
            const active = i === index;
            return (
              <figure
                key={item.name}
                className={active ? "tm-quotes__slide is-active" : "tm-quotes__slide"}
                aria-roledescription="slide"
                aria-label={`${i + 1} of ${count}`}
                aria-hidden={!active}
              >
                <img className="tm-quotes__image" src={item.image} alt="" loading="lazy" decoding="async" />
                <div className="tm-quotes__panel">
                  <span className="tm-quotes__label">Client testimonial</span>
                  <blockquote>
                    <p>&ldquo;{item.quote}&rdquo;</p>
                  </blockquote>
                  <figcaption>
                    <strong>{item.name}</strong>
                    <span>{item.role}</span>
                  </figcaption>
                </div>
              </figure>
            );
          })}
        </div>

        <button
          type="button"
          className="tm-quotes__arrow tm-quotes__arrow--prev"
          aria-label="Previous testimonial"
          onClick={() => go(index - 1)}
        >
          <ArrowIcon direction="left" />
        </button>
        <button
          type="button"
          className="tm-quotes__arrow tm-quotes__arrow--next"
          aria-label="Next testimonial"
          onClick={() => go(index + 1)}
        >
          <ArrowIcon direction="right" />
        </button>
        <button
          type="button"
          className="tm-quotes__pause"
          aria-label={playing ? "Pause testimonials" : "Play testimonials"}
          aria-pressed={!playing}
          onClick={() => setPlaying((value) => !value)}
        >
          <span className={playing ? "tm-quotes__pause-icon" : "tm-quotes__play-icon"} aria-hidden="true" />
        </button>
      </div>

      <ul className="tm-quotes__dots" aria-label="Choose a testimonial">
        {TESTIMONIALS.map((item, i) => (
          <li key={item.name}>
            <button
              type="button"
              aria-label={`Show testimonial ${i + 1}`}
              aria-pressed={i === index}
              className={i === index ? "is-active" : undefined}
              onClick={() => go(i)}
            />
          </li>
        ))}
      </ul>
    </section>
  );
}
