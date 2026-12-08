/* Toasts: short, non-blocking feedback in the bottom-right corner (same look and timings as before). */
import { useSyncExternalStore } from "react";

export type ToastKind = "ok" | "error" | "info";

interface ToastItem {
  id: number;
  message: string;
  kind: ToastKind;
  leaving: boolean;
}

const VISIBLE_MS = 4200;
const FADE_MS = 320;

let items: ToastItem[] = [];
let nextId = 1;
const listeners = new Set<() => void>();

function emit(): void {
  listeners.forEach((listener) => listener());
}

function subscribe(listener: () => void): () => void {
  listeners.add(listener);
  return () => {
    listeners.delete(listener);
  };
}

function snapshot(): ToastItem[] {
  return items;
}

/** Shows a toast. Call from anywhere in the app. */
export function toast(message: string, kind: ToastKind = "info"): void {
  const id = nextId++;
  items = [...items, { id, message, kind, leaving: false }];
  emit();
  window.setTimeout(() => {
    items = items.map((item) => (item.id === id ? { ...item, leaving: true } : item));
    emit();
    window.setTimeout(() => {
      items = items.filter((item) => item.id !== id);
      emit();
    }, FADE_MS);
  }, VISIBLE_MS);
}

/** Renders the active toasts. Mount once per page. */
export function ToastHost() {
  const current = useSyncExternalStore(subscribe, snapshot, snapshot);

  return (
    <div id="toastWrap" className="toast-wrap" role="status" aria-live="polite">
      {current.map((item) => {
        const modifier = item.kind === "error" ? " toast--error" : item.kind === "ok" ? " toast--ok" : "";
        return (
          <div
            key={item.id}
            className={`toast${modifier}`}
            style={item.leaving ? { transition: `opacity ${FADE_MS / 1000}s`, opacity: 0 } : undefined}
          >
            {item.message}
          </div>
        );
      })}
    </div>
  );
}
