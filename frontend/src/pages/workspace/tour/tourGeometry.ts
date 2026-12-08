/* Tour geometry: the spotlight around a target and the card position, as the legacy tour.js calculated them. */
import type { CSSProperties } from "react";

const SPOT_PADDING = 6;
const CARD_MARGIN = 16;
const SHEET_BREAKPOINT = 640;
const DEFAULT_CARD_WIDTH = 360;
const DEFAULT_CARD_HEIGHT = 220;

export interface Rect {
  top: number;
  left: number;
  right: number;
  bottom: number;
  width: number;
  height: number;
}

export interface CardSize {
  width: number;
  height: number;
}

/** Where the card goes. On narrow screens it becomes a sheet at the bottom and has no fixed position. */
export type CardPlacement = { sheet: true } | { sheet: false; top: number; left: number };

export interface TargetLayout {
  rect: Rect;
  card: CardPlacement;
}

export function readRect(element: Element): Rect {
  const box = element.getBoundingClientRect();
  return { top: box.top, left: box.left, right: box.right, bottom: box.bottom, width: box.width, height: box.height };
}

/** Measures the card as it is now, with the legacy fallback size when it is not rendered. */
export function cardSizeOf(card: HTMLElement | null): CardSize {
  return {
    width: card?.offsetWidth || DEFAULT_CARD_WIDTH,
    height: card?.offsetHeight || DEFAULT_CARD_HEIGHT,
  };
}

export function measureTarget(element: HTMLElement, card: CardSize): TargetLayout {
  const rect = readRect(element);
  return { rect, card: placeCard(rect, card) };
}

/** The spotlight is the target rectangle with a small margin. */
export function spotStyle(rect: Rect): CSSProperties {
  return {
    top: rect.top - SPOT_PADDING,
    left: rect.left - SPOT_PADDING,
    width: rect.width + SPOT_PADDING * 2,
    height: rect.height + SPOT_PADDING * 2,
  };
}

/** Places the card below the target, else above it, else beside it in the bottom corner. */
export function placeCard(rect: Rect, size: CardSize): CardPlacement {
  const viewportWidth = window.innerWidth;
  const viewportHeight = window.innerHeight;
  if (viewportWidth < SHEET_BREAKPOINT) return { sheet: true };

  const { width, height } = size;
  let left = Math.min(Math.max(rect.left, CARD_MARGIN), viewportWidth - width - CARD_MARGIN);
  let top: number;
  if (rect.bottom + height + CARD_MARGIN * 2 < viewportHeight) {
    top = rect.bottom + CARD_MARGIN;
  } else if (rect.top - height - CARD_MARGIN > 0) {
    top = rect.top - height - CARD_MARGIN;
  } else {
    top = Math.max(CARD_MARGIN, viewportHeight - height - CARD_MARGIN);
    left = Math.min(Math.max(rect.right + CARD_MARGIN, CARD_MARGIN), viewportWidth - width - CARD_MARGIN);
  }
  return { sheet: false, top: Math.round(top), left: Math.round(left) };
}
