/* Contractor pre-bid query form: tender details, the queries, and the generate action.
   After a failed check it moves focus to the first invalid field; after adding a query it scrolls to and focuses the new one. */
import { useEffect, useRef, type FormEvent } from "react";
import { BidQueryField } from "./BidQueryField";
import { BidQueryHeader } from "./BidQueryHeader";
import { BidQueryQueryCard } from "./BidQueryQueryCard";
import {
  DETAIL_ORDER,
  DETAIL_SPECS,
  MAX_QUERIES,
  detailPath,
  fieldIdOf,
  type BidQueryDraft,
  type DetailKey,
  type FieldErrors,
  type QueryKey,
} from "./bidQueryModel";

export interface BidQueryHandlers {
  onBackToChooser: () => void;
  onChangeDetail: (key: DetailKey, value: string) => void;
  onBlurDetail: (key: DetailKey, value: string) => void;
  onChangeQuery: (index: number, key: QueryKey, value: string) => void;
  onBlurQuery: (index: number, key: QueryKey, value: string) => void;
  onAddQuery: () => void;
  onRemoveQuery: (index: number) => void;
  onClear: () => void;
  onSubmit: () => void;
}

interface BidQueryContractorProps {
  draft: BidQueryDraft;
  errors: FieldErrors;
  pending: boolean;
  focus: { id: string } | null;
  handlers: BidQueryHandlers;
}

export function BidQueryContractor({ draft, errors, pending, focus, handlers }: BidQueryContractorProps) {
  const listRef = useRef<HTMLDivElement | null>(null);
  const focusNewQuery = useRef(false);
  const queryCount = draft.queries.length;

  useEffect(() => {
    if (focus) document.getElementById(focus.id)?.focus();
  }, [focus]);

  useEffect(() => {
    if (!focusNewQuery.current) return;
    focusNewQuery.current = false;
    const cards = Array.from(listRef.current?.querySelectorAll<HTMLElement>(".bq-query") ?? []);
    const last = cards.at(-1);
    if (!last) return;
    last.scrollIntoView({ behavior: "smooth", block: "center" });
    last.querySelector("input")?.focus();
  }, [queryCount]);

  function handleAdd(): void {
    focusNewQuery.current = true;
    handlers.onAddQuery();
  }

  return (
    <>
      <BidQueryHeader
        title="Contractor pre-bid query"
        lead="Complete the tender details and the queries, then generate the workbook."
        onBack={handlers.onBackToChooser}
      />
      <form
        id="bq-form"
        className="bq-form"
        noValidate
        onSubmit={(event: FormEvent<HTMLFormElement>) => {
          event.preventDefault();
          handlers.onSubmit();
        }}
      >
        <section className="panel bq-panel">
          <div className="panel__head">
            <b>Tender details</b>
          </div>
          <div className="bq-details">
            {DETAIL_ORDER.map((key) => (
              <BidQueryField
                key={key}
                id={fieldIdOf(detailPath(key))}
                spec={DETAIL_SPECS[key]}
                value={draft.details[key]}
                error={errors[detailPath(key)] ?? ""}
                onChange={(value) => handlers.onChangeDetail(key, value)}
                onBlur={(value) => handlers.onBlurDetail(key, value)}
              />
            ))}
          </div>
        </section>
        <section className="panel bq-panel">
          <div className="panel__head">
            <div>
              <b>Queries</b>{" "}
              <span className="small muted" id="bq-query-count">
                {`${queryCount} of ${MAX_QUERIES}`}
              </span>
            </div>
            <button
              className="btn btn--ghost btn--sm"
              type="button"
              id="bq-add"
              disabled={queryCount >= MAX_QUERIES}
              onClick={handleAdd}
            >
              Add query
            </button>
          </div>
          <p className="bq-error" id="bq-queries-error" role="alert">
            {errors.queries ?? ""}
          </p>
          <div id="bq-queries" className="bq-queries" ref={listRef}>
            {draft.queries.map((query, index) => (
              <BidQueryQueryCard
                key={index}
                index={index}
                query={query}
                errors={errors}
                canRemove={queryCount > 1}
                onChange={(key, value) => handlers.onChangeQuery(index, key, value)}
                onBlur={(key, value) => handlers.onBlurQuery(index, key, value)}
                onRemove={() => handlers.onRemoveQuery(index)}
              />
            ))}
          </div>
        </section>
        <div className="bq-actions">
          <button className="btn btn--ghost" type="button" onClick={handlers.onClear}>
            Clear form
          </button>
          <button className="btn btn--primary" type="submit" id="bq-submit" disabled={pending}>
            {pending ? "Generating workbook..." : "Generate workbook"}
          </button>
        </div>
      </form>
    </>
  );
}
