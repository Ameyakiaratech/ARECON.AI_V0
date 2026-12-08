/* Mounts one page's React tree into #root. Every HTML entry calls this once. */
import type { ReactElement } from "react";
import { createRoot } from "react-dom/client";
import { ToastHost } from "./toast";

export function mountPage(page: string, content: ReactElement): void {
  document.body.dataset.page = page;
  const container = document.getElementById("root");
  if (!container) throw new Error("The page has no #root element.");
  createRoot(container).render(
    <>
      {content}
      <ToastHost />
    </>,
  );
}
