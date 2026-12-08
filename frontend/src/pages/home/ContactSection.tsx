/* Home page contact section: the intro and the shared contact form. */
import { ContactForm } from "../../shared/forms/ContactForm";
import "../../styles/contact-form.css";

export function ContactSection() {
  return (
    <section className="ax-contact" id="contact" aria-labelledby="contact-title">
      <div className="container ax-contact__inner">
        <div className="ax-contact__intro">
          <span className="ax-kicker">Contact us</span>
          <h2 id="contact-title" className="ax-h2">
            Talk to the ARECON.AI team.
          </h2>
          <p>
            Tell us about your bids and what you need. We will reply to your work email. Fields marked * are required.
          </p>
        </div>
        <ContactForm />
      </div>
    </section>
  );
}
