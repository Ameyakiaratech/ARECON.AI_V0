/* Filter bar for the project and tender lists: a name search and an alphabetical sort. The sort direction is a
   preference, so it is remembered between visits. */
import type { SortDirection } from "../preferences";
import { updatePreferences } from "../preferences";

interface NameSortBarProps {
  query: string;
  onQueryChange: (value: string) => void;
  direction: SortDirection;
  count: number;
  noun: string;
}

export function NameSortBar({ query, onQueryChange, direction, count, noun }: NameSortBarProps) {
  return (
    <div className="wsh-filter" role="search">
      <label className="wsh-filter__search">
        <span className="visually-hidden">{`Search ${noun}`}</span>
        <svg viewBox="0 0 24 24" width="16" height="16" aria-hidden="true">
          <circle cx="11" cy="11" r="7" fill="none" stroke="currentColor" strokeWidth="1.8" />
          <path d="M20 20l-3.5-3.5" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" />
        </svg>
        <input
          type="search"
          value={query}
          placeholder={`Search ${noun} by name`}
          onChange={(event) => onQueryChange(event.target.value)}
        />
      </label>
      <div className="wsh-filter__sort" role="group" aria-label="Sort by name">
        <span className="small muted">Sort</span>
        <button
          type="button"
          className={`wsh-chip${direction === "asc" ? " is-active" : ""}`}
          aria-pressed={direction === "asc"}
          onClick={() => updatePreferences({ sortDirection: "asc" })}
        >
          A to Z
        </button>
        <button
          type="button"
          className={`wsh-chip${direction === "desc" ? " is-active" : ""}`}
          aria-pressed={direction === "desc"}
          onClick={() => updatePreferences({ sortDirection: "desc" })}
        >
          Z to A
        </button>
      </div>
      <span className="small muted wsh-filter__count">{`${count} ${count === 1 ? noun.replace(/s$/, "") : noun}`}</span>
    </div>
  );
}

/** Sorts by name using natural order, so "Tender 2" comes before "Tender 10". Filters by a case-insensitive query. */
export function sortAndFilterByName<T extends { name: string }>(
  items: readonly T[],
  direction: SortDirection,
  query: string,
): T[] {
  const needle = query.trim().toLowerCase();
  const filtered = needle ? items.filter((item) => item.name.toLowerCase().includes(needle)) : [...items];
  const collator = new Intl.Collator("en-GB", { numeric: true, sensitivity: "base" });
  filtered.sort((a, b) => collator.compare(a.name, b.name));
  return direction === "desc" ? filtered.reverse() : filtered;
}
