import { useSiteEffects } from "../../shared/site/siteEffects";
import { SiteFooter } from "../../shared/site/SiteFooter";
import { SiteHeader } from "../../shared/site/SiteHeader";
import { AboutSection } from "./AboutSection";
import { BrandVideoSection } from "./BrandVideoSection";
import { ContactSection } from "./ContactSection";
import { CtaSection } from "./CtaSection";
import { FaqSection } from "./FaqSection";
import { HeroSection } from "./HeroSection";
import { ProblemsSection } from "./ProblemsSection";
import { SolutionsSection } from "./SolutionsSection";
import { TestimonialsSection } from "./TestimonialsSection";

export function HomePage() {
  useSiteEffects();

  return (
    <>
      <SiteHeader />
      <main style={{ overflowX: "clip" }}>
        <HeroSection />
        <AboutSection />
        <ProblemsSection />
        <SolutionsSection />
        <BrandVideoSection />
        <TestimonialsSection />
        <FaqSection />
        <ContactSection />
        <CtaSection />
      </main>
      <SiteFooter />
    </>
  );
}
