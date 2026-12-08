/* File picker with a dropzone and the list of selected files. Controlled: the parent owns the selection.
   Drag and drop is enabled only where the legacy page had it (the tender analysis form). */
import { Fragment, useState, type DragEvent } from "react";
import { ACCEPT_ATTRIBUTE, formatMegabytes, pickSupportedFiles } from "./fileSelection";

interface FileDropzoneProps {
  inputId: string;
  listId: string;
  /** Optional id for the dropzone label (the tender form uses "dropzone"). */
  labelId?: string;
  hint: string;
  maxFiles: number;
  draggable?: boolean;
  files: File[];
  onChange: (files: File[]) => void;
}

export function FileDropzone({
  inputId,
  listId,
  labelId,
  hint,
  maxFiles,
  draggable = false,
  files,
  onChange,
}: FileDropzoneProps) {
  const [over, setOver] = useState(false);

  function accept(list: FileList | null): void {
    onChange(pickSupportedFiles(Array.from(list ?? []), maxFiles));
  }

  function handleDragOver(event: DragEvent<HTMLLabelElement>): void {
    event.preventDefault();
    setOver(true);
  }

  function handleDragLeave(event: DragEvent<HTMLLabelElement>): void {
    event.preventDefault();
    setOver(false);
  }

  function handleDrop(event: DragEvent<HTMLLabelElement>): void {
    event.preventDefault();
    setOver(false);
    accept(event.dataTransfer.files);
  }

  const dragProps = draggable
    ? {
        onDragEnter: handleDragOver,
        onDragOver: handleDragOver,
        onDragLeave: handleDragLeave,
        onDrop: handleDrop,
      }
    : {};

  return (
    <>
      <input
        id={inputId}
        type="file"
        multiple
        hidden
        accept={ACCEPT_ATTRIBUTE}
        onChange={(event) => accept(event.target.files)}
      />
      <label
        className={over ? "dropzone is-over" : "dropzone"}
        id={labelId}
        htmlFor={inputId}
        {...dragProps}
      >
        <b>Drop files here or click to choose</b>
        <span className="small muted">{hint}</span>
      </label>
      <div className="file-list" id={listId}>
        {files.map((file, index) => (
          <Fragment key={`${index}-${file.name}`}>
            {index > 0 ? <br /> : null}
            {`${file.name} · ${formatMegabytes(file.size)} MB`}
          </Fragment>
        ))}
      </div>
    </>
  );
}
