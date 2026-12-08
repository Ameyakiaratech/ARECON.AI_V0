/* Bid query (#/bid-query): chooser, contractor query form and workbook result. Each visit starts at the chooser. */
import { useEffect, useRef, useState } from "react";
import { toast } from "../../../shared/toast";
import { messageOf } from "../shared/errors";
import { saveBlob } from "../shared/download";
import { requestWorkbook, workbookFilename } from "./bidQueryApi";
import {
  afterBlur,
  afterChange,
  detailMessage,
  detailPath,
  fieldIdOf,
  firstErrorPath,
  MAX_QUERIES,
  newDraft,
  newQueryDraft,
  queryMessage,
  queryPath,
  toRequestBody,
  validateDraft,
  withoutQueryErrors,
  type BidQueryDraft,
  type DetailKey,
  type FieldErrors,
  type QueryDraft,
  type QueryKey,
  type WorkbookFile,
} from "./bidQueryModel";
import { BidQueryChooser } from "./BidQueryChooser";
import { BidQueryContractor, type BidQueryHandlers } from "./BidQueryContractor";
import { BidQueryResult } from "./BidQueryResult";

type Mode = "chooser" | "contractor" | "result";

interface BidQueryState {
  mode: Mode;
  draft: BidQueryDraft;
  errors: FieldErrors;
  pending: boolean;
  result: WorkbookFile | null;
  /** Set after a failed check so the first invalid field can take focus. A new object each time. */
  focus: { id: string } | null;
}

function freshState(mode: Mode): BidQueryState {
  return { mode, draft: newDraft(), errors: {}, pending: false, result: null, focus: null };
}

export function BidQueryView() {
  const [state, setState] = useState<BidQueryState>(() => freshState("chooser"));
  const mounted = useRef(false);

  useEffect(() => {
    mounted.current = true;
    return () => {
      mounted.current = false;
    };
  }, []);

  function update(change: (current: BidQueryState) => BidQueryState): void {
    setState((current) => change(current));
  }

  function changeDetail(key: DetailKey, value: string): void {
    update((current) => ({
      ...current,
      draft: { ...current.draft, details: { ...current.draft.details, [key]: value } },
      errors: afterChange(current.errors, detailPath(key), detailMessage(key, value)),
    }));
  }

  function blurDetail(key: DetailKey, value: string): void {
    update((current) => ({
      ...current,
      errors: afterBlur(current.errors, detailPath(key), detailMessage(key, value)),
    }));
  }

  function changeQuery(index: number, key: QueryKey, value: string): void {
    update((current) => ({
      ...current,
      draft: { ...current.draft, queries: replaceQuery(current.draft, index, key, value) },
      errors: afterChange(current.errors, queryPath(index, key), queryMessage(index, key, value)),
    }));
  }

  function blurQuery(index: number, key: QueryKey, value: string): void {
    update((current) => ({
      ...current,
      errors: afterBlur(current.errors, queryPath(index, key), queryMessage(index, key, value)),
    }));
  }

  function addQuery(): void {
    update((current) => {
      if (current.draft.queries.length >= MAX_QUERIES) return current;
      return {
        ...current,
        draft: { ...current.draft, queries: [...current.draft.queries, newQueryDraft()] },
      };
    });
  }

  function removeQuery(index: number): void {
    update((current) => {
      if (current.draft.queries.length === 1) return current;
      return {
        ...current,
        draft: { ...current.draft, queries: current.draft.queries.filter((_, position) => position !== index) },
        errors: withoutQueryErrors(current.errors),
      };
    });
  }

  function clearForm(): void {
    if (window.confirm("Clear the form? The entered details and queries will be removed.")) {
      setState(freshState("contractor"));
    }
  }

  async function submit(): Promise<void> {
    if (state.pending) return;
    const errors = validateDraft(state.draft);
    const firstError = firstErrorPath(errors);
    if (firstError) {
      update((current) => ({ ...current, errors, focus: { id: fieldIdOf(firstError) } }));
      toast("Please correct the highlighted fields.", "error");
      return;
    }

    const body = toRequestBody(state.draft);
    update((current) => ({ ...current, errors: {}, pending: true }));
    try {
      const response = await requestWorkbook(body);
      const blob = await response.blob();
      if (!mounted.current) return;
      const result: WorkbookFile = {
        blob,
        filename: workbookFilename(response),
        vendor: body.vendor_name,
        project: body.project_name,
        count: body.queries.length,
      };
      update((current) => ({ ...current, mode: "result", pending: false, result }));
      toast("Workbook generated. You can download it now.", "ok");
    } catch (error) {
      if (!mounted.current) return;
      update((current) => ({ ...current, pending: false }));
      toast(messageOf(error, "The workbook could not be generated."), "error");
    }
  }

  function download(): void {
    if (state.result) saveBlob(state.result.blob, state.result.filename);
  }

  const handlers: BidQueryHandlers = {
    onBackToChooser: () => setState(freshState("chooser")),
    onChangeDetail: changeDetail,
    onBlurDetail: blurDetail,
    onChangeQuery: changeQuery,
    onBlurQuery: blurQuery,
    onAddQuery: addQuery,
    onRemoveQuery: removeQuery,
    onClear: clearForm,
    onSubmit: () => void submit(),
  };

  return (
    <div id="bq-root">
      {state.mode === "chooser" ? (
        <BidQueryChooser onStartContractor={() => update((current) => ({ ...current, mode: "contractor" }))} />
      ) : null}
      {state.mode === "contractor" ? (
        <BidQueryContractor
          draft={state.draft}
          errors={state.errors}
          pending={state.pending}
          focus={state.focus}
          handlers={handlers}
        />
      ) : null}
      {state.mode === "result" && state.result ? (
        <BidQueryResult
          result={state.result}
          onEdit={() => update((current) => ({ ...current, mode: "contractor" }))}
          onNew={() => setState(freshState("contractor"))}
          onDownload={download}
          onBackToChooser={handlers.onBackToChooser}
        />
      ) : null}
    </div>
  );
}

function replaceQuery(draft: BidQueryDraft, index: number, key: QueryKey, value: string): QueryDraft[] {
  return draft.queries.map((query, position) => (position === index ? { ...query, [key]: value } : query));
}
