/* The solutions Arecon provides. Shared by the homepage section, the Solutions menu and the Solutions page.
   Each id is an anchor that the menus and footer link to. Solutions without an image render as text-only cards. */
export interface Solution {
  id: string;
  image?: string;
  phase: string;
  title: string;
  text: string;
  points: string[];
}

export const SOLUTIONS: Solution[] = [
  {
    id: "solutions-pre-tender",
    image: "/assets/img/solutions/pre-tender.jpg",
    phase: "Before you bid",
    title: "Pre-tender analysis",
    text: "Decide with confidence before you commit a single hour to the bid.",
    points: [
      "What is the project cost?",
      "What is the built-up area?",
      "What is the project timeline?",
      "Should we participate or not?",
    ],
  },
  {
    id: "solutions-tender-pack",
    image: "/assets/img/solutions/tender-pack.jpg",
    phase: "Tender review",
    title: "Tender pack analysis",
    text: "Every decision-critical detail from the tender, consolidated into one clear document.",
    points: [
      "Legal terms and obligations",
      "Plant and machinery (P&M) requirements",
      "Geographical and site conditions",
      "Cost, drawings and BOQ",
      "Risk management, all in one document",
    ],
  },
  {
    id: "solutions-bid-queries",
    phase: "Clarifications",
    title: "Bid queries",
    text: "Surface every question the client must answer before you submit.",
    points: [
      "Gaps and ambiguities in the scope",
      "Conflicts between tender documents",
      "Missing drawings, quantities and specifications",
      "A clarification list ready to send",
    ],
  },
  {
    id: "solutions-factor-analysis",
    phase: "Deep analysis",
    title: "Factor-wise analysis",
    text: "A detailed, document-by-document view of every factor that shapes the bid.",
    points: [
      "Legal, geographical and P&M analysis",
      "Risk management and cost review",
      "Project timeline assessment",
      "Visual dashboards with Gantt and pie charts",
    ],
  },
  {
    id: "solutions-submission",
    phase: "Submission",
    title: "Customised submission documents",
    text: "A final bid document, shaped for each client and ready to send.",
    points: [
      "Tailored to the client's requirements",
      "Built from the verified analysis",
      "Released only after reviewer approval",
    ],
  },
];
