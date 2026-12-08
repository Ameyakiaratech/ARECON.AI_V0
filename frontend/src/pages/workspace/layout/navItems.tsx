/* Sidebar entries. Dashboard comes first; Operations holds the working pages; Settings and Feedback follow.
   The icons are simple line icons drawn in the same style as the legacy set. */
import type { ReactNode } from "react";
import type { NavSection, SettingsSection } from "../router/routes";

export interface NavItem {
  section: NavSection;
  label: string;
  /** Hash the item opens. */
  href: string;
  /** Roles that see the entry. Omitted means every role. */
  roles?: readonly string[];
  icon: ReactNode;
}

export interface NavGroup {
  /** Heading shown above the group. Omitted for the first, untitled group. */
  title?: string;
  items: readonly NavItem[];
}

export interface SettingsItem {
  section: SettingsSection;
  label: string;
}

const stroke = { fill: "none", stroke: "currentColor", strokeWidth: 1.8, strokeLinecap: "round" as const, strokeLinejoin: "round" as const };

export const DASHBOARD_ITEM: NavItem = {
  section: "dashboard",
  label: "Dashboard",
  href: "#/dashboard",
  icon: (
    <svg viewBox="0 0 24 24" {...stroke}>
      <rect x="3" y="3" width="7" height="9" rx="1.5" />
      <rect x="14" y="3" width="7" height="5" rx="1.5" />
      <rect x="14" y="12" width="7" height="9" rx="1.5" />
      <rect x="3" y="16" width="7" height="5" rx="1.5" />
    </svg>
  ),
};

export const OPERATIONS_ITEMS: readonly NavItem[] = [
  {
    section: "pretender",
    label: "Pre-tender",
    href: "#/pretender",
    roles: ["analyst", "admin", "reviewer"],
    icon: (
      <svg viewBox="0 0 24 24" {...stroke}>
        <circle cx="11" cy="11" r="7" />
        <path d="M20 20l-3.5-3.5" />
      </svg>
    ),
  },
  {
    section: "tenders",
    label: "Tender Pack analysis",
    href: "#/tenders",
    icon: (
      <svg viewBox="0 0 24 24" {...stroke}>
        <path d="M8 6h13M8 12h13M8 18h13M3 6h.01M3 12h.01M3 18h.01" />
      </svg>
    ),
  },
  {
    section: "bid-query",
    label: "Bid management",
    href: "#/bid-query",
    icon: (
      <svg viewBox="0 0 24 24" {...stroke}>
        <path d="M7 4h8l4 4v12H7z" />
        <path d="M15 4v4h4M9 13h6M9 17h4" />
      </svg>
    ),
  },
  {
    section: "review",
    label: "Review queue",
    href: "#/review",
    roles: ["reviewer", "admin"],
    icon: (
      <svg viewBox="0 0 24 24" {...stroke}>
        <path d="M9 11l3 3 8-8" />
        <path d="M20 12v7a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V7a2 2 0 0 1 2-2h9" />
      </svg>
    ),
  },
  {
    section: "subscription",
    label: "Subscription",
    href: "#/subscription",
    icon: (
      <svg viewBox="0 0 24 24" {...stroke}>
        <rect x="3" y="5" width="18" height="14" rx="2" />
        <path d="M3 10h18M7 15h4" />
      </svg>
    ),
  },
];

export const FEEDBACK_ITEM: NavItem = {
  section: "feedback",
  label: "Feedback",
  href: "#/feedback",
  icon: (
    <svg viewBox="0 0 24 24" {...stroke}>
      <path d="M4 5h16v11H9l-5 4z" />
      <path d="M8 9h8M8 12h5" />
    </svg>
  ),
};

export const SETTINGS_ITEM: NavItem = {
  section: "settings",
  label: "Settings",
  href: "#/settings/account",
  icon: (
    <svg viewBox="0 0 24 24" {...stroke}>
      <circle cx="12" cy="12" r="3" />
      <path d="M19.4 15a1.7 1.7 0 0 0 .3 1.8l.1.1a2 2 0 1 1-2.8 2.8l-.1-.1a1.7 1.7 0 0 0-1.8-.3 1.7 1.7 0 0 0-1 1.5V21a2 2 0 1 1-4 0v-.1a1.7 1.7 0 0 0-1.1-1.5 1.7 1.7 0 0 0-1.8.3l-.1.1a2 2 0 1 1-2.8-2.8l.1-.1a1.7 1.7 0 0 0 .3-1.8 1.7 1.7 0 0 0-1.5-1H3a2 2 0 1 1 0-4h.1a1.7 1.7 0 0 0 1.5-1.1 1.7 1.7 0 0 0-.3-1.8l-.1-.1a2 2 0 1 1 2.8-2.8l.1.1a1.7 1.7 0 0 0 1.8.3H9a1.7 1.7 0 0 0 1-1.5V3a2 2 0 1 1 4 0v.1a1.7 1.7 0 0 0 1 1.5 1.7 1.7 0 0 0 1.8-.3l.1-.1a2 2 0 1 1 2.8 2.8l-.1.1a1.7 1.7 0 0 0-.3 1.8V9a1.7 1.7 0 0 0 1.5 1H21a2 2 0 1 1 0 4h-.1a1.7 1.7 0 0 0-1.5 1z" />
    </svg>
  ),
};

export const SETTINGS_ITEMS: readonly SettingsItem[] = [
  { section: "account", label: "User account" },
  { section: "configurations", label: "Configurations" },
  { section: "archive", label: "Archive" },
];
