/* One bid query field: label, character count, input or textarea, and the inline error (role="alert" when set). */
import type { FieldSpec } from "./bidQueryModel";

interface BidQueryFieldProps {
  id: string;
  spec: FieldSpec;
  /** Textareas with the query text use four rows; the others use three. */
  rows?: number;
  value: string;
  error: string;
  onChange: (value: string) => void;
  onBlur: (value: string) => void;
}

export function BidQueryField({ id, spec, rows = 3, value, error, onChange, onBlur }: BidQueryFieldProps) {
  const errorId = `${id}-error`;
  const invalidProps = error ? { "aria-invalid": true, "aria-describedby": errorId } : {};
  const commonProps = {
    id,
    maxLength: spec.max,
    placeholder: spec.placeholder,
    value,
    onChange: (event: { target: { value: string } }) => onChange(event.target.value),
    onBlur: (event: { target: { value: string } }) => onBlur(event.target.value),
    ...invalidProps,
  };

  return (
    <div className="field bq-field">
      <div className="bq-field__label">
        <label htmlFor={id}>
          {spec.label}
          {spec.required ? (
            <>
              {" "}
              <span className="bq-req" aria-hidden="true">
                *
              </span>
            </>
          ) : null}
        </label>
        <span className="bq-count" data-count-for={id}>
          {`${value.length} / ${spec.max}`}
        </span>
      </div>
      {spec.textarea ? (
        <textarea className="bq-textarea" rows={rows} {...commonProps} />
      ) : (
        <input className="input" type="text" {...commonProps} />
      )}
      <p className="bq-error" id={errorId} role={error ? "alert" : undefined}>
        {error}
      </p>
    </div>
  );
}
