/* Shared layout for the Privacy Policy, Terms of Use and Cookie Policy pages. */
import { SiteFooter } from "../../shared/site/SiteFooter";
import { SiteHeader } from "../../shared/site/SiteHeader";
import { useSiteEffects } from "../../shared/site/siteEffects";
import "../../styles/legal-page.css";
import type { LegalDocument } from "./documents";

export function LegalPage({ document }: { document: LegalDocument }) {
  useSiteEffects();

  return (
    <div className="lg-page">
      <SiteHeader />
      <main>
        <header className="lg-hero">
          <div className="container">
            <span className="lg-eyebrow">Legal</span>
            <h1>{document.title}</h1>
            <p className="lg-summary">{document.summary}</p>
            <p className="lg-updated">Last updated: {document.updated}</p>
          </div>
        </header>

        <div className="container lg-body">
          <nav className="lg-toc" aria-label="On this page">
            <p className="lg-toc__title">On this page</p>
            <ol>
              {document.sections.map((section) => (
                <li key={section.id}>
                  <a href={`#${section.id}`}>{section.title.replace(/^\d+\.\s*/, "")}</a>
                </li>
              ))}
            </ol>
          </nav>

          <article className="lg-content">
            {document.sections.map((section) => (
              <section key={section.id} id={section.id} className="lg-section">
                <h2>{section.title}</h2>
                {section.paragraphs?.map((paragraph) => (
                  <p key={paragraph}>{paragraph}</p>
                ))}
                {section.items ? (
                  <ul>
                    {section.items.map((item) => (
                      <li key={item}>{item}</li>
                    ))}
                  </ul>
                ) : null}
              </section>
            ))}
          </article>
        </div>
      </main>
      <SiteFooter />
    </div>
  );
}
