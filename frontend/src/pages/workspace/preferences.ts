/* Workspace preferences, kept in this browser (localStorage). They change how the screens look and sort; they are
   not sent to the API. Read through usePreferences so every screen updates together when a setting changes. */
import { useSyncExternalStore } from "react";

export type SortDirection = "asc" | "desc";

export interface WorkspacePreferences {
  /** Initial alphabetical order for the project and tender lists. */
  sortDirection: SortDirection;
  /** Whether the sidebar is open when the workspace loads. */
  sidebarOpen: boolean;
  /** How many recent items the dashboard lists. */
  recentCount: number;
}

export const RECENT_COUNT_OPTIONS = [4, 6, 10] as const;

const STORAGE_KEY = "arecon.workspace.preferences";

const DEFAULTS: WorkspacePreferences = { sortDirection: "asc", sidebarOpen: true, recentCount: 6 };

let cached: WorkspacePreferences | null = null;
const listeners = new Set<() => void>();

function load(): WorkspacePreferences {
  try {
    const raw = window.localStorage.getItem(STORAGE_KEY);
    if (!raw) return DEFAULTS;
    const parsed = JSON.parse(raw) as Partial<WorkspacePreferences>;
    return {
      sortDirection: parsed.sortDirection === "desc" ? "desc" : "asc",
      sidebarOpen: typeof parsed.sidebarOpen === "boolean" ? parsed.sidebarOpen : DEFAULTS.sidebarOpen,
      recentCount: RECENT_COUNT_OPTIONS.includes(parsed.recentCount as (typeof RECENT_COUNT_OPTIONS)[number])
        ? (parsed.recentCount as number)
        : DEFAULTS.recentCount,
    };
  } catch {
    return DEFAULTS;
  }
}

export function readPreferences(): WorkspacePreferences {
  if (!cached) cached = load();
  return cached;
}

export function updatePreferences(patch: Partial<WorkspacePreferences>): void {
  cached = { ...readPreferences(), ...patch };
  try {
    window.localStorage.setItem(STORAGE_KEY, JSON.stringify(cached));
  } catch {
    /* storage blocked: the setting still applies for this visit */
  }
  listeners.forEach((listener) => listener());
}

function subscribe(listener: () => void): () => void {
  listeners.add(listener);
  return () => {
    listeners.delete(listener);
  };
}

export function usePreferences(): WorkspacePreferences {
  return useSyncExternalStore(subscribe, readPreferences, readPreferences);
}
