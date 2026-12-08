/* Contact and demo request form, shared by the home page and the Support page.
   Validates input in the browser. Sending is not connected yet: CONTACT_ENDPOINT must be set to the approved
   destination before submissions are accepted, so no success message is shown without a real destination. */
import { useId, useState, type FormEvent } from "react";
import "../../styles/contact-form.css";

/** Where submissions are posted. Null until the destination is approved. */
const CONTACT_ENDPOINT: string | null = null;

const INTERESTS = [
  { value: "demo", label: "Book a demo" },
  { value: "consultancy", label: "Consultancy with experts" },
  { value: "team", label: "Get connected with the team" },
  { value: "plan", label: "Help choosing a plan" },
  { value: "other", label: "Something else" },
];

type FormValues = {
  name: string;
  email: string;
  company: string;
  role: string;
  phone: string;
  interest: string;
  message: string;
  consent: boolean;
};

type FormErrors = Partial<Record<keyof FormValues, string>>;

const EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/;
const PHONE_RE = /^\+?[0-9\s()-]{7,20}$/;

function emptyValues(defaultInterest: string): FormValues {
  return {
    name: "",
    email: "",
    company: "",
    role: "",
    phone: "",
    interest: defaultInterest,
    message: "",
    consent: false,
  };
}

function validateContact(values: FormValues): FormErrors {
  const errors: FormErrors = {};
  if (values.name.trim().length < 2) errors.name = "Enter your full name.";
  if (!EMAIL_RE.test(values.email.trim())) errors.email = "Enter a valid work email address.";
  if (values.company.trim().length < 2) errors.company = "Enter your company name.";
  if (values.phone.trim() && !PHONE_RE.test(values.phone.trim())) errors.phone = "Enter a valid phone number.";
  if (values.message.trim().length < 10) errors.message = "Tell us a little more (at least 10 characters).";
  if (!values.consent) errors.consent = "Please agree so we can reply to your message.";
  return errors;
}

type Status = "idle" | "sending" | "sent" | "unavailable" | "failed";

type ContactFormProps = {
  /** The interest selected when the form opens. */
  defaultInterest?: string;
};

export function ContactForm({ defaultInterest = "demo" }: ContactFormProps) {
  const [values, setValues] = useState<FormValues>(() => emptyValues(defaultInterest));
  const [errors, setErrors] = useState<FormErrors>({});
  const [status, setStatus] = useState<Status>("idle");
  const id = useId();

  const update = <K extends keyof FormValues>(key: K, value: FormValues[K]) => {
    setValues((current) => ({ ...current, [key]: value }));
    setErrors((current) => ({ ...current, [key]: undefined }));
  };

  const onSubmit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    const found = validateContact(values);
    setErrors(found);
    if (Object.keys(found).length > 0) return;

    if (!CONTACT_ENDPOINT) {
      setStatus("unavailable");
      return;
    }

    setStatus("sending");
    try {
      const response = await fetch(CONTACT_ENDPOINT, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ ...values, name: values.name.trim(), email: values.email.trim() }),
      });
      if (!response.ok) throw new Error(`Status ${response.status}`);
      setValues(emptyValues(defaultInterest));
      setStatus("sent");
    } catch {
      setStatus("failed");
    }
  };

  const field = (key: keyof FormValues) => ({
    id: `${id}-${key}`,
    "aria-invalid": Boolean(errors[key]) || undefined,
    "aria-describedby": errors[key] ? `${id}-${key}-error` : undefined,
  });

  return (
    <form className="ax-contact__form" onSubmit={onSubmit} noValidate>
      <div className="ax-contact__row">
        <label className="ax-field">
          <span>Full name *</span>
          <input type="text" autoComplete="name" value={values.name} onChange={(e) => update("name", e.target.value)} {...field("name")} />
          {errors.name ? <small id={`${id}-name-error`} role="alert">{errors.name}</small> : null}
        </label>
        <label className="ax-field">
          <span>Work email *</span>
          <input type="email" autoComplete="email" value={values.email} onChange={(e) => update("email", e.target.value)} {...field("email")} />
          {errors.email ? <small id={`${id}-email-error`} role="alert">{errors.email}</small> : null}
        </label>
      </div>

      <div className="ax-contact__row">
        <label className="ax-field">
          <span>Company *</span>
          <input type="text" autoComplete="organization" value={values.company} onChange={(e) => update("company", e.target.value)} {...field("company")} />
          {errors.company ? <small id={`${id}-company-error`} role="alert">{errors.company}</small> : null}
        </label>
        <label className="ax-field">
          <span>Your role</span>
          <input type="text" autoComplete="organization-title" value={values.role} onChange={(e) => update("role", e.target.value)} {...field("role")} />
        </label>
      </div>

      <div className="ax-contact__row">
        <label className="ax-field">
          <span>Phone (optional)</span>
          <input type="tel" autoComplete="tel" value={values.phone} onChange={(e) => update("phone", e.target.value)} {...field("phone")} />
          {errors.phone ? <small id={`${id}-phone-error`} role="alert">{errors.phone}</small> : null}
        </label>
        <label className="ax-field">
          <span>What can we help with?</span>
          <select value={values.interest} onChange={(e) => update("interest", e.target.value)} {...field("interest")}>
            {INTERESTS.map((option) => (
              <option key={option.value} value={option.value}>
                {option.label}
              </option>
            ))}
          </select>
        </label>
      </div>

      <label className="ax-field">
        <span>Message *</span>
        <textarea rows={4} value={values.message} onChange={(e) => update("message", e.target.value)} {...field("message")} />
        {errors.message ? <small id={`${id}-message-error`} role="alert">{errors.message}</small> : null}
      </label>

      <label className="ax-consent">
        <input type="checkbox" checked={values.consent} onChange={(e) => update("consent", e.target.checked)} aria-invalid={Boolean(errors.consent) || undefined} />
        <span>I agree that ARECON.AI may use these details to reply to my enquiry. We do not share them for marketing.</span>
      </label>
      {errors.consent ? <small className="ax-contact__error" role="alert">{errors.consent}</small> : null}

      <div className="ax-contact__submit">
        <button type="submit" className="btn btn--accent" disabled={status === "sending"}>
          {status === "sending" ? "Sending..." : "Send message"}
        </button>
        <p className="ax-contact__status" role="status" aria-live="polite">
          {status === "sent" ? "Thank you. Your message has been sent." : null}
          {status === "unavailable" ? "Sending is not connected yet. Please use Start tender analysis, or book a demo from the header." : null}
          {status === "failed" ? "We could not send your message. Please try again." : null}
        </p>
      </div>
    </form>
  );
}
