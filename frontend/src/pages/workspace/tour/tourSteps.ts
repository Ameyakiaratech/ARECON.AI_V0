/* Product tour steps, in the legacy order and wording. A step may open a route, point at an element and be limited to roles. */

export interface TourStep {
  /** Hash to show before the step (for example "#/tenders"). */
  route?: string;
  /** CSS selector of the element to point at. Without one, the card is centred. */
  target?: string;
  title: string;
  body: string;
  /** Roles that see this step. Omitted means every role. */
  roles?: readonly string[];
}

export const TOUR_STEPS: readonly TourStep[] = [
  {
    route: "#/dashboard",
    title: "Welcome to Arecon",
    body: "This short tour explains each part of the workspace and what it is for. It takes about two minutes. You can skip it at any time, and replay it from the sidebar.",
  },
  {
    route: "#/dashboard",
    target: ".wsh-kpis",
    title: "Your dashboard",
    body: "The dashboard summarises your pre-tender projects and tender packs, what is awaiting review, and your recent activity. Select a figure to open its list.",
  },
  {
    target: ".wsh-toggle",
    title: "Open and close the sidebar",
    body: "Use the + button at the bottom left to close the sidebar when you want more room, and to open it again.",
  },
  {
    route: "#/tenders",
    target: '[data-route="tenders"]',
    title: "Tender Pack analysis",
    body: "Every tender pack you analyse appears here with its current stage. Open a tender to follow its progress, review flagged answers and download the approved report.",
  },
  {
    route: "#/tenders",
    target: 'a[href="#/new"]',
    title: "Start a new analysis",
    body: "Upload a tender pack: the notice, conditions, bill of quantities and drawings. Each file is checked for type and malware, then encrypted before it is stored.",
    roles: ["analyst", "admin"],
  },
  {
    route: "#/pretender",
    target: '[data-route="pretender"]',
    title: "Pre-tender screening",
    body: "Screen a tender before you commit to buying it. Upload the public documents to get a one-page snapshot of eligibility, location, estimated cost, scope and risk, with the source of each figure. The decision to participate is recorded here.",
  },
  {
    route: "#/bid-query",
    target: '[data-route="bid-query"]',
    title: "Bid management",
    body: "Prepare pre-bid queries for the client. Complete the contractor query form and download the workbook in the standard format. Every download is a new file.",
  },
  {
    route: "#/review",
    target: '[data-route="review"]',
    title: "Review queue",
    body: "Reviewers check each flagged answer beside its source page, then confirm, correct or exclude it. Approval releases the report.",
    roles: ["reviewer", "admin"],
  },
  {
    route: "#/subscription",
    target: '[data-route="subscription"]',
    title: "Subscription",
    body: "Compare the Basic, Professional and Enterprise plans, and see which one suits your bid team.",
  },
  {
    route: "#/settings/account",
    target: '[data-route="settings"]',
    title: "Settings",
    body: "Settings holds your user account, the configurations for this browser, and the archive. Archived projects and tenders leave the working lists until you restore them.",
  },
  {
    route: "#/feedback",
    target: '[data-route="feedback"]',
    title: "Feedback",
    body: "Tell the team what works, what is confusing and what you need. Your feedback helps us prioritise the next changes.",
  },
  {
    target: ".app__user",
    title: "Your account",
    body: "This shows who is signed in. Use Sign out when you have finished. You can replay this tour at any time with the Product tour button above it.",
  },
  {
    title: "You are ready",
    body: "Start with a tender pack, or screen a tender before you buy it. Each page explains its own steps as you work.",
  },
];

/** The steps a role sees, in order. */
export function stepsForRole(role: string | undefined): TourStep[] {
  return TOUR_STEPS.filter((step) => !step.roles || (role !== undefined && step.roles.includes(role)));
}
