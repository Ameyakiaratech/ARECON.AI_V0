/* New tender analysis (#/new, #/new?project=<id>). Uploads the tender pack and opens the new tender on success. */
import { useState, type FormEvent } from "react";
import { toast } from "../../../shared/toast";
import { messageOf } from "../shared/errors";
import { FileDropzone } from "../shared/FileDropzone";
import { appendFiles } from "../shared/fileSelection";
import { ViewHeader } from "../shared/ViewHeader";
import { createTender } from "./tenderApi";

const MAX_FILES = 25;

interface NewTenderViewProps {
  linkedProjectId: string | null;
}

export function NewTenderView({ linkedProjectId }: NewTenderViewProps) {
  const [name, setName] = useState("");
  const [files, setFiles] = useState<File[]>([]);
  const [submitting, setSubmitting] = useState(false);

  async function handleSubmit(event: FormEvent<HTMLFormElement>): Promise<void> {
    event.preventDefault();
    if (files.length === 0 || submitting) return;
    setSubmitting(true);

    const form = new FormData();
    const trimmedName = name.trim();
    if (trimmedName) form.append("name", trimmedName);
    if (linkedProjectId) form.append("project_id", linkedProjectId);
    appendFiles(form, files);

    try {
      const tender = await createTender(form);
      toast(`Analysis started for ${tender.name}.`, "ok");
      window.location.hash = `#/tender/${tender.id}`;
    } catch (error) {
      toast(messageOf(error), "error");
      setSubmitting(false);
    }
  }

  return (
    <>
      <ViewHeader
        eyebrow="New analysis"
        title="Upload a tender pack"
        lead="PDF, DOCX and XLSX files. Each file is checked, scanned and encrypted before processing."
      />
      {linkedProjectId ? (
        <div className="notice notice--info">
          This tender is linked to a pre-tender project. Analysis is allowed only after a participate decision.
        </div>
      ) : null}
      <form id="uploadForm" className="panel" noValidate onSubmit={(event) => void handleSubmit(event)}>
        <div className="field">
          <label htmlFor="tenderName">Tender name</label>
          <input
            className="input"
            id="tenderName"
            maxLength={200}
            placeholder="for example, Mahad Colony Residential Package"
            value={name}
            onChange={(event) => setName(event.target.value)}
          />
        </div>
        <FileDropzone
          inputId="files"
          listId="fileList"
          labelId="dropzone"
          hint={`Up to ${MAX_FILES} files, 50 MB each`}
          maxFiles={MAX_FILES}
          draggable
          files={files}
          onChange={setFiles}
        />
        <div className="row" style={{ justifyContent: "flex-end", marginTop: 22 }}>
          <button
            className="btn btn--primary"
            id="submitUpload"
            type="submit"
            disabled={files.length === 0 || submitting}
          >
            {submitting ? "Uploading..." : "Start analysis"}
          </button>
        </div>
      </form>
    </>
  );
}
