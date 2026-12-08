/* Loads data for a view, and again whenever reload() is called. A reload keeps the data on screen,
   so polling does not flash the loading placeholder. Responses from superseded loads are ignored.
   Callers must pass a memoised load function (useCallback). */
import { useCallback, useEffect, useState } from "react";
import { messageOf } from "./errors";

export type LoadState<T> =
  | { status: "loading" }
  | { status: "error"; message: string }
  | { status: "ready"; data: T };

export interface Loader<T> {
  state: LoadState<T>;
  reload: () => void;
}

export function useLoader<T>(load: () => Promise<T>): Loader<T> {
  const [state, setState] = useState<LoadState<T>>({ status: "loading" });
  const [version, setVersion] = useState(0);

  useEffect(() => {
    let current = true;
    load().then(
      (data) => {
        if (current) setState({ status: "ready", data });
      },
      (error: unknown) => {
        if (current) setState({ status: "error", message: messageOf(error) });
      },
    );
    return () => {
      current = false;
    };
  }, [load, version]);

  const reload = useCallback(() => setVersion((value) => value + 1), []);
  return { state, reload };
}
