/* Archive for projects and tenders. Archived items leave the working lists and appear under Settings > Archive.
   The archive is kept per user in this browser only. It does not change the item on the server, so other users
   still see it. Restoring an item puts it back in the lists. */
import { useSyncExternalStore } from "react";

export type ArchivedKind = "project" | "tender";

export interface ArchivedItem {
  kind: ArchivedKind;
  id: string;
  name: string;
  archivedAt: string;
}

const KEY_PREFIX = "arecon.workspace.archive.";

const EMPTY: readonly ArchivedItem[] = [];
const cache = new Map<string, { raw: string | null; items: readonly ArchivedItem[] }>();
const listeners = new Set<() => void>();

function storageKey(userSub: string): string {
  return `${KEY_PREFIX}${userSub}`;
}

function readRaw(userSub: string): string | null {
  try {
    return window.localStorage.getItem(storageKey(userSub));
  } catch {
    return null;
  }
}

/** Returns a stable array for the same stored value, so React does not re-render on every read. */
function readItems(userSub: string): readonly ArchivedItem[] {
  const raw = readRaw(userSub);
  const entry = cache.get(userSub);
  if (entry && entry.raw === raw) return entry.items;

  let items: readonly ArchivedItem[] = EMPTY;
  if (raw) {
    try {
      const parsed = JSON.parse(raw) as ArchivedItem[];
      items = Array.isArray(parsed) ? parsed : EMPTY;
    } catch {
      items = EMPTY;
    }
  }
  cache.set(userSub, { raw, items });
  return items;
}

function writeItems(userSub: string, items: readonly ArchivedItem[]): void {
  try {
    window.localStorage.setItem(storageKey(userSub), JSON.stringify(items));
  } catch {
    /* storage blocked: the change lasts for this visit only */
  }
  listeners.forEach((listener) => listener());
}

export function archiveItem(userSub: string, item: Omit<ArchivedItem, "archivedAt">): void {
  const current = readItems(userSub).filter((entry) => !(entry.kind === item.kind && entry.id === item.id));
  writeItems(userSub, [{ ...item, archivedAt: new Date().toISOString() }, ...current]);
}

export function restoreItem(userSub: string, kind: ArchivedKind, id: string): void {
  writeItems(
    userSub,
    readItems(userSub).filter((entry) => !(entry.kind === kind && entry.id === id)),
  );
}

function subscribe(listener: () => void): () => void {
  listeners.add(listener);
  return () => {
    listeners.delete(listener);
  };
}

/** The archived items for a user, newest first. */
export function useArchive(userSub: string): readonly ArchivedItem[] {
  return useSyncExternalStore(
    subscribe,
    () => readItems(userSub),
    () => readItems(userSub),
  );
}

/** The ids archived by this user, for one kind. Used to hide items from the working lists. */
export function archivedIds(items: readonly ArchivedItem[], kind: ArchivedKind): Set<string> {
  return new Set(items.filter((entry) => entry.kind === kind).map((entry) => entry.id));
}
