/* Subscription plans content. One source for the public site and the workspace, so they cannot drift apart. */

export type PlanId = "individual" | "individual-plus" | "teams";

export interface PlanFeature {
  text: string;
  /** Shown with an "In development" tag. */
  soon?: boolean;
}

export interface Plan {
  id: PlanId;
  name: string;
  summary: string;
  seats: string;
  features: readonly PlanFeature[];
  reason: string;
}

/** true = included, false = not included, "soon" = in development, any other string = a value. */
export type CompareValue = boolean | "soon" | string;

export const PLANS: readonly Plan[] = [
  {
    id: "individual",
    name: "Basic",
    summary: "For one bid professional who analyses tenders one at a time.",
    seats: "1 user account",
    features: [
      { text: "Microsoft Entra sign-in for one user" },
      { text: "Pre-tender document upload: drawings, BOQ and specifications" },
      { text: "Pre-tender analysis on eligibility, location, cost, scope and risk" },
      { text: "Original tender document upload: NIT, conditions, BOQ and drawings" },
      { text: "Tender analysis summary report: one consolidated document" },
      { text: "All reports saved to your SharePoint" },
    ],
    reason:
      "You work alone and need one cited summary for each tender. This plan covers pre-tender screening, the tender analysis and the consolidated summary report.",
  },
  {
    id: "individual-plus",
    name: "Professional",
    summary: "The Basic plan, with factor-wise analysis for deeper bid decisions.",
    seats: "1 user account",
    features: [
      { text: "Everything in Basic" },
      { text: "Factor-wise analysis: Legal, Planning and Management, Drawing and Finance", soon: true },
      { text: "A separate analysis document for each of the four factors", soon: true },
      { text: "Tender submission information document, ready to assemble the bid", soon: true },
    ],
    reason:
      "You work alone but need the legal, planning and management, drawing and finance findings as separate documents, and a submission information document. Professional adds these to everything in Basic.",
  },
  {
    id: "teams",
    name: "Enterprise",
    summary: "A shared workspace for bid teams of up to 10 people.",
    seats: "Up to 10 user accounts",
    features: [
      { text: "Everything in Professional" },
      { text: "Up to 10 Microsoft Entra accounts, created by the team admin" },
      { text: "Create a team for each analysis factor" },
      { text: "Assign roles and tasks to members, for example legal document analysis to one person" },
      { text: "Track the progress of assigned tasks" },
      { text: "Factor-wise analysis for each team", soon: true },
    ],
    reason:
      "More than one person works on the tender, so the work needs to be split, assigned and tracked. Enterprise lets the team admin create up to 10 accounts, set up a team for each factor and assign tasks to members.",
  },
];

/** Comparison rows: label, then the value for Basic, Professional and Enterprise. */
export const COMPARE: ReadonlyArray<readonly [string, readonly [CompareValue, CompareValue, CompareValue]]> = [
  ["User accounts", ["1", "1", "Up to 10"]],
  ["Microsoft Entra sign-in", [true, true, true]],
  ["Pre-tender document upload and analysis", [true, true, true]],
  ["Original tender document upload", [true, true, true]],
  ["Tender analysis summary report", [true, true, true]],
  ["Factor-wise analysis: Legal, Planning and Management, Drawing, Finance", [false, "soon", "soon"]],
  ["A separate analysis document for each factor", [false, "soon", "soon"]],
  ["Tender submission information document", [false, "soon", "soon"]],
  ["Create teams and assign roles", [false, false, true]],
  ["Assign and track tasks for team members", [false, false, true]],
  ["Reports saved to your SharePoint", [true, true, true]],
];

export interface ChoiceOption {
  value: string;
  text: string;
}

export interface ChoiceQuestion {
  id: "size" | "factors";
  label: string;
  options: readonly ChoiceOption[];
}

export const QUESTIONS: readonly ChoiceQuestion[] = [
  {
    id: "size",
    label: "How many people will work on tender analysis?",
    options: [
      { value: "solo", text: "Only me" },
      { value: "team", text: "A team of two to ten" },
    ],
  },
  {
    id: "factors",
    label: "Do you need legal, planning and management, drawing and finance findings as separate documents?",
    options: [
      { value: "yes", text: "Yes" },
      { value: "no", text: "No" },
    ],
  },
];

export type ChoiceAnswers = Partial<Record<ChoiceQuestion["id"], string>>;

/** Suggests a plan from the two answers. Enterprise first, then Professional, otherwise Basic. */
export function recommend(answers: ChoiceAnswers): Plan {
  if (answers.size === "team") return PLANS[2];
  if (answers.factors === "yes") return PLANS[1];
  return PLANS[0];
}
