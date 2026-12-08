/* Small presentational pieces shared by the workspace views. */
import type { ReactNode } from "react";
import type { StoredFile } from "../types";

export function LoadingState() {
  return (
    <div className="empty">
      <div className="skeleton" style={{ width: 240, margin: "0 auto 14px" }} />
      <div className="skeleton" style={{ width: 160, margin: "0 auto" }} />
    </div>
  );
}

export function ErrorNotice({ message }: { message: string }) {
  return (
    <div className="notice notice--error" role="alert">
      {message}
    </div>
  );
}

export function EmptyState({ title, children }: { title: string; children?: ReactNode }) {
  return (
    <div className="empty">
      <h3>{title}</h3>
      {children}
    </div>
  );
}

/** A table of stored files: name, extension and size in KB. */
export function FileTable({ files }: { files: StoredFile[] }) {
  return (
    <table className="table">
      <tbody>
        {files.map((file, index) => (
          <tr key={`${index}-${file.name}`}>
            <td>{file.name}</td>
            <td className="small muted">{file.extension.toUpperCase()}</td>
            <td className="num small muted">{`${(file.size_bytes / 1024).toFixed(0)} KB`}</td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}
