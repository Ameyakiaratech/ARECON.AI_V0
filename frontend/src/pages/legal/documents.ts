/* Legal documents for the public website: Privacy Policy, Terms of Use and Cookie Policy.
   These are drafts written from the facts of the website and the product. They must be reviewed by counsel before
   publication. Items marked as open in the review notes need a decision from the company. */

export type LegalSection = {
  id: string;
  title: string;
  paragraphs?: string[];
  items?: string[];
};

export type LegalDocument = {
  key: "privacy" | "terms" | "cookies";
  title: string;
  summary: string;
  updated: string;
  sections: LegalSection[];
};

const UPDATED = "6 December 2026";
const CONTACT_EMAIL = "BD@kiaratech.ai";

export const PRIVACY: LegalDocument = {
  key: "privacy",
  title: "Privacy Policy",
  summary:
    "How Kiaratech Solutions collects, uses and protects personal information when you visit ARECON.AI, request a demo, or use the platform.",
  updated: UPDATED,
  sections: [
    {
      id: "who-we-are",
      title: "1. Who we are",
      paragraphs: [
        "ARECON.AI is a product of Kiaratech Solutions (“we”, “us”). This policy explains how we handle personal information on the ARECON.AI website and in the platform.",
        `You can contact us at ${CONTACT_EMAIL}. Our Navi Mumbai office is at Office No. 1106, Haware Infotech Park, Sector 30A, Vashi (Opposite Inorbit Mall), Navi Mumbai, Maharashtra 400703. We also have an office in London at 60 Tottenham Court Road, Office 250, Fitzrovia, London W1T 2EW.`,
      ],
    },
    {
      id: "what-we-collect",
      title: "2. Information we collect",
      paragraphs: ["We collect the following information, depending on how you use the website and the platform."],
      items: [
        "Enquiry and demo requests: your name, work email address, company, role, phone number (optional), the topic you select and your message.",
        "Account information: the details needed to sign in and manage your workspace, such as your name and email address.",
        "Tender documents: the files you upload for analysis. These can contain personal information of people named in tender packs, so we treat them as confidential customer content.",
        "Technical information: basic records needed to run and secure the service, such as pages requested, the time of a request and the browser type.",
      ],
    },
    {
      id: "how-we-use",
      title: "3. How we use information",
      paragraphs: ["We use personal information to:"],
      items: [
        "respond to enquiries, arrange demonstrations and talk to you about our services;",
        "create and run accounts, and provide the tender analysis you ask for;",
        "keep the platform secure, including keeping audit records of actions taken in a workspace;",
        "meet our legal and regulatory obligations; and",
        "understand how the website is used so that we can improve it.",
      ],
    },
    {
      id: "ai-processing",
      title: "4. Use of AI and personal data in tender documents",
      paragraphs: [
        "ARECON.AI uses AI models to read tender documents. Before any text leaves the platform, personal data is masked where the platform can identify it. The model receives only the short excerpts needed for each question, not the full tender pack.",
        "Every answer carries a reference to its source so that a reviewer can check it. A reviewer approves answers before they are released.",
      ],
    },
    {
      id: "sharing",
      title: "5. Who we share information with",
      paragraphs: [
        "We do not sell personal information, and we do not share it for marketing. We share it only:",
      ],
      items: [
        "with service providers who host, operate or support the platform, under written agreements that limit their use of the data to providing that service;",
        "where the law requires it, or to protect the rights and safety of people using the service.",
      ],
    },
    {
      id: "transfers",
      title: "6. Where information is processed",
      paragraphs: [
        "Personal information may be processed in the United Kingdom and in India, where we have offices. Where information moves between these places or to a service provider, we use appropriate safeguards.",
      ],
    },
    {
      id: "retention",
      title: "7. How long we keep information",
      paragraphs: [
        "We keep personal information only as long as needed for the purposes in this policy, or as the law requires. How long tender documents and their analysis are kept, and how they are removed, is set out in the order or agreement you accept with us.",
      ],
    },
    {
      id: "security",
      title: "8. Security",
      paragraphs: [
        "We protect information with encryption in transit and at rest, access limited to the people who need it, and audit logging. Our Security page describes these controls in more detail.",
      ],
    },
    {
      id: "rights",
      title: "9. Your rights",
      paragraphs: [
        "Depending on where you live, you may have the right to access, correct or delete your personal information, to object to or restrict some uses, to withdraw consent, and to receive a copy of your data. To use these rights, contact us at " +
          CONTACT_EMAIL +
          ". We may need to confirm your identity first.",
        "You can also complain to the data protection authority in your country. In the United Kingdom this is the Information Commissioner’s Office.",
      ],
    },
    {
      id: "children",
      title: "10. Children",
      paragraphs: [
        "ARECON.AI is a business service and is not aimed at children. We do not knowingly collect personal information from children.",
      ],
    },
    {
      id: "changes",
      title: "11. Changes to this policy",
      paragraphs: [
        "We may update this policy. The date at the top shows when it last changed. For significant changes we will tell you on the website or by email.",
      ],
    },
    {
      id: "contact",
      title: "12. Contact us",
      paragraphs: [`Questions about this policy go to ${CONTACT_EMAIL}.`],
    },
  ],
};

export const TERMS: LegalDocument = {
  key: "terms",
  title: "Terms of Use",
  summary:
    "The terms that apply when you use the ARECON.AI website and platform, including what the analysis does and does not replace.",
  updated: UPDATED,
  sections: [
    {
      id: "agreement",
      title: "1. Agreement",
      paragraphs: [
        "These terms apply to your use of the ARECON.AI website and platform, operated by Kiaratech Solutions. By using the website or the platform you agree to them. If you use the platform for an organisation, you confirm that you can bind that organisation.",
      ],
    },
    {
      id: "service",
      title: "2. The service",
      paragraphs: [
        "ARECON.AI provides AI-assisted analysis of tender documents. This includes pre-tender analysis, tender pack analysis, bid queries, factor-wise analysis and the preparation of submission documents, as described on our website.",
        "The analysis supports professional judgement. It does not replace it. A qualified person must review every output before it is used in a bid, a submission or any decision. The platform is designed so that a reviewer confirms, corrects or excludes flagged answers before anything is released.",
      ],
    },
    {
      id: "accounts",
      title: "3. Accounts",
      items: [
        "Keep your sign-in details confidential and do not share them.",
        "Give accurate information when you register or request a demo.",
        "Tell us promptly at " + CONTACT_EMAIL + " if you think your account has been used without permission.",
      ],
    },
    {
      id: "plans",
      title: "4. Plans and fees",
      paragraphs: [
        "Plans are described on our Subscriptions page. Pricing is confirmed for each customer. The commercial terms of a plan, including fees, payment and renewal, are set out in the order or agreement you accept with us.",
      ],
    },
    {
      id: "your-content",
      title: "5. Your content",
      paragraphs: [
        "You keep ownership of the tender documents and other content you upload (“Your content”). You give us the rights we need to process Your content in order to provide the service, and to keep the audit records described in the Security page.",
        "You confirm that you have the rights to upload Your content, and that doing so does not breach any law or any third party’s rights.",
      ],
    },
    {
      id: "acceptable-use",
      title: "6. Acceptable use",
      paragraphs: ["You must not:"],
      items: [
        "use the service for any unlawful purpose;",
        "try to access another customer’s tenders or workspaces;",
        "copy, reverse engineer or attempt to extract the platform’s models, prompts or code;",
        "upload malicious software or content designed to disrupt the service;",
        "overload the service or interfere with other users.",
      ],
    },
    {
      id: "ip",
      title: "7. Intellectual property",
      paragraphs: [
        "The ARECON.AI platform, website, branding and content are owned by Kiaratech Solutions or its licensors. These terms do not give you any right to them other than the right to use the service as permitted here.",
      ],
    },
    {
      id: "availability",
      title: "8. Availability and changes",
      paragraphs: [
        "We work to keep the platform available and reliable, but we do not guarantee that it will be uninterrupted or error-free. We may change or improve the service, and we will tell you about changes that materially affect what you use.",
      ],
    },
    {
      id: "disclaimers",
      title: "9. Disclaimers",
      paragraphs: [
        "The website and the platform are provided on an “as is” basis to the extent permitted by law. AI outputs can be incomplete or incorrect, which is why review by a qualified person is required.",
      ],
    },
    {
      id: "liability",
      title: "10. Limitation of liability",
      paragraphs: [
        "To the extent permitted by law, we are not liable for indirect or consequential loss, or for loss arising from reliance on an output that was not reviewed as section 2 requires. Our total liability is limited as set out in the order or agreement you accept with us.",
      ],
    },
    {
      id: "termination",
      title: "11. Ending use",
      paragraphs: [
        "You can stop using the service at any time. We may suspend or end access if these terms are breached. On ending, your right to use the platform stops, and we handle your content as described in the Privacy Policy.",
      ],
    },
    {
      id: "law",
      title: "12. Governing law",
      paragraphs: [
        "These terms, and any dispute arising from them, are governed by the law and courts set out in the order or agreement you accept with us.",
      ],
    },
    {
      id: "changes",
      title: "13. Changes to these terms",
      paragraphs: [
        "We may update these terms. The date at the top shows when they last changed. Continued use after a change means you accept the updated terms.",
      ],
    },
    {
      id: "contact",
      title: "14. Contact us",
      paragraphs: [`Questions about these terms go to ${CONTACT_EMAIL}.`],
    },
  ],
};

export const COOKIES: LegalDocument = {
  key: "cookies",
  title: "Cookie Policy",
  summary:
    "What the ARECON.AI website stores in your browser, why, and how you can control it.",
  updated: UPDATED,
  sections: [
    {
      id: "what-are-cookies",
      title: "1. What cookies and similar storage are",
      paragraphs: [
        "Cookies are small files a website stores on your device. Browsers also offer other storage, such as session storage, which keeps data only for the length of a browsing session. This policy covers both.",
      ],
    },
    {
      id: "what-we-use",
      title: "2. What we use",
      paragraphs: [
        "The ARECON.AI public website does not set cookies, and it does not use analytics or advertising trackers. The platform uses browser session storage for the purposes below.",
      ],
    },
    {
      id: "table",
      title: "3. Storage we use",
      items: [
        "Sign-in token (session storage): keeps you signed in while you use the workspace. Removed when you sign out or close the browser tab.",
        "Guided tour flag (session storage): records that the workspace tour has been shown in this session, so it is not repeated. Removed when you close the browser tab.",
        "Fonts (third-party request): our pages load fonts from Google Fonts. This request can send your IP address to Google. Google’s privacy policy applies to it.",
      ],
    },
    {
      id: "strictly-necessary",
      title: "4. Strictly necessary storage",
      paragraphs: [
        "The sign-in token and the session data are strictly necessary to provide the platform you asked for, so they do not need your consent. We do not use them for tracking.",
      ],
    },
    {
      id: "control",
      title: "5. How to control storage",
      paragraphs: [
        "You can clear session storage or block storage for a site in your browser settings. If you do, you may be signed out of the platform, and the guided tour may appear again.",
      ],
    },
    {
      id: "changes",
      title: "6. Changes to this policy",
      paragraphs: [
        "If we add cookies or trackers in future, we will update this policy first and, where the law requires, ask for your consent before they are set.",
      ],
    },
    {
      id: "contact",
      title: "7. Contact us",
      paragraphs: [`Questions about this policy go to ${CONTACT_EMAIL}.`],
    },
  ],
};
