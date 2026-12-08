/* Progress stage cards. Stages before the active one are complete, the active one is in progress, the rest are waiting. */
import type { CSSProperties } from "react";

export interface StageItem {
  label: string;
  state: "is-done" | "is-active" | "";
}

/** Marks stages before activeIndex as done and the stage at activeIndex as active. */
export function stageItems(labels: readonly string[], activeIndex: number): StageItem[] {
  return labels.map((label, index) => ({
    label,
    state: index < activeIndex ? "is-done" : index === activeIndex ? "is-active" : "",
  }));
}

const STATE_TEXT: Record<StageItem["state"], string> = {
  "is-done": "Complete",
  "is-active": "In progress",
  "": "Waiting",
};

export function StageCards({ items, style }: { items: StageItem[]; style?: CSSProperties }) {
  return (
    <div className="stages" style={style}>
      {items.map((item) => (
        <div key={item.label} className={item.state ? `stage ${item.state}` : "stage"}>
          <b>{item.label}</b>
          {STATE_TEXT[item.state]}
        </div>
      ))}
    </div>
  );
}
