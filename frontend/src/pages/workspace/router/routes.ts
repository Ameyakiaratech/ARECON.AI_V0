/* Hash routes of the workspace. Role redirects and the nav highlighting follow the legacy app.js. */

export type SettingsSection = "account" | "configurations" | "archive";

export type Route =
  | { kind: "dashboard" }
  | { kind: "tenders" }
  | { kind: "review" }
  | { kind: "new"; linkedProjectId: string | null }
  | { kind: "tender"; tenderId: string }
  | { kind: "pretender" }
  | { kind: "pretender-new" }
  | { kind: "pretender-project"; projectId: string }
  | { kind: "subscription" }
  | { kind: "bid-query" }
  | { kind: "feedback" }
  | { kind: "settings"; section: SettingsSection };

/** The sidebar entries that can be highlighted. */
export type NavSection =
  | "dashboard"
  | "pretender"
  | "tenders"
  | "bid-query"
  | "review"
  | "subscription"
  | "feedback"
  | "settings";

export interface ResolvedRoute {
  /** The view to show, or null while a redirect is pending. */
  route: Route | null;
  /** A hash to navigate to instead (legacy role redirects). */
  redirect: string | null;
}

const TENDER_PATH = /^#\/tender\/([^/]+)$/;
const PRETENDER_PROJECT_PATH = /^#\/pretender\/project\/([^/]+)$/;
const SETTINGS_PATH = /^#\/settings(?:\/([^/?]+))?$/;
const LINKED_PROJECT = /[?&]project=([^&]+)/;
const SETTINGS_SECTIONS: readonly SettingsSection[] = ["account", "configurations", "archive"];

/** Resolves a location hash for a role. An empty hash opens the dashboard; unknown hashes show the tender list. */
export function resolveRoute(rawHash: string, role: string): ResolvedRoute {
  const hash = rawHash || "#/dashboard";

  const tender = TENDER_PATH.exec(hash);
  if (tender) return found({ kind: "tender", tenderId: decodeURIComponent(tender[1]) });

  if (hash === "#/new" || hash.startsWith("#/new?")) {
    if (role === "reviewer") return redirect("#/review");
    const linked = LINKED_PROJECT.exec(hash);
    return found({ kind: "new", linkedProjectId: linked ? decodeURIComponent(linked[1]) : null });
  }
  if (hash === "#/dashboard" || hash === "#/start") return found({ kind: "dashboard" });
  if (hash === "#/pretender") return found({ kind: "pretender" });
  if (hash === "#/pretender/new") {
    if (role === "reviewer") return redirect("#/pretender");
    return found({ kind: "pretender-new" });
  }

  const project = PRETENDER_PROJECT_PATH.exec(hash);
  if (project) return found({ kind: "pretender-project", projectId: decodeURIComponent(project[1]) });

  if (hash === "#/subscription") return found({ kind: "subscription" });
  if (hash === "#/bid-query") return found({ kind: "bid-query" });
  if (hash === "#/review") return found({ kind: "review" });
  if (hash === "#/feedback") return found({ kind: "feedback" });

  const settings = SETTINGS_PATH.exec(hash);
  if (settings) {
    const requested = settings[1] as SettingsSection | undefined;
    if (!requested) return redirect("#/settings/account");
    if (SETTINGS_SECTIONS.includes(requested)) return found({ kind: "settings", section: requested });
    return redirect("#/settings/account");
  }

  return found({ kind: "tenders" });
}

export function navSectionOf(route: Route | null): NavSection | null {
  if (!route) return null;
  switch (route.kind) {
    case "dashboard":
      return "dashboard";
    case "tenders":
    case "tender":
    case "new":
      return "tenders";
    case "pretender":
    case "pretender-new":
    case "pretender-project":
      return "pretender";
    case "review":
      return "review";
    case "subscription":
      return "subscription";
    case "bid-query":
      return "bid-query";
    case "feedback":
      return "feedback";
    case "settings":
      return "settings";
  }
}

function found(route: Route): ResolvedRoute {
  return { route, redirect: null };
}

function redirect(target: string): ResolvedRoute {
  return { route: null, redirect: target };
}
