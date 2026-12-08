/* One numbered query in the form. Remove is disabled when it is the only query. */
import { BidQueryField } from "./BidQueryField";
import { QUERY_SPECS, fieldIdOf, queryPath, type FieldErrors, type QueryDraft, type QueryKey } from "./bidQueryModel";

interface BidQueryQueryCardProps {
  index: number;
  query: QueryDraft;
  errors: FieldErrors;
  canRemove: boolean;
  onChange: (key: QueryKey, value: string) => void;
  onBlur: (key: QueryKey, value: string) => void;
  onRemove: () => void;
}

export function BidQueryQueryCard({ index, query, errors, canRemove, onChange, onBlur, onRemove }: BidQueryQueryCardProps) {
  const field = (key: QueryKey) => (
    <BidQueryField
      id={fieldIdOf(queryPath(index, key))}
      spec={QUERY_SPECS[key]}
      rows={key === "query" ? 4 : 3}
      value={query[key]}
      error={errors[queryPath(index, key)] ?? ""}
      onChange={(value) => onChange(key, value)}
      onBlur={(value) => onBlur(key, value)}
    />
  );

  return (
    <article className="bq-query" data-query={index}>
      <header className="bq-query__head">
        <span className="bq-query__no">{`Query ${String(index + 1).padStart(2, "0")}`}</span>
        <button className="btn btn--ghost btn--sm" type="button" disabled={!canRemove} onClick={onRemove}>
          Remove
        </button>
      </header>
      <div className="bq-query__grid">
        {field("topic")}
        {field("description")}
        {field("reference")}
      </div>
      <div className="bq-query__wide">
        {field("tender_text")}
        {field("query")}
      </div>
    </article>
  );
}
