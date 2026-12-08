/* Section 1: the project's pre-tender documents. Documents can be added only while the project is in pre-tender and has none. */
import { useState } from "react";
import { toast } from "../../../shared/toast";
import { messageOf } from "../shared/errors";
import { FileDropzone } from "../shared/FileDropzone";
import { FileTable } from "../shared/ui";
import type { Project } from "../types";
import { uploadPreTenderDocuments } from "./pretenderApi";

const MAX_FILES = 10;

interface ProjectDocumentsProps {
  project: Project;
  change: boolean;
  onChanged: () => void;
}

export function ProjectDocuments({ project, change, onChanged }: ProjectDocumentsProps) {
  const canAdd = change && project.stage === "pre_tender" && project.files.length === 0;

  return (
    <section className="panel">
      <div className="panel__head">
        <b>1. Pre-tender documents</b>
        <span className="small muted">{`${project.files.length} of ${MAX_FILES}`}</span>
      </div>
      {project.files.length > 0 ? (
        <FileTable files={project.files} />
      ) : (
        <p className="small muted">No documents uploaded yet.</p>
      )}
      {canAdd ? <AddDocuments projectId={project.id} onAdded={onChanged} /> : null}
    </section>
  );
}

function AddDocuments({ projectId, onAdded }: { projectId: string; onAdded: () => void }) {
  const [files, setFiles] = useState<File[]>([]);
  const [uploading, setUploading] = useState(false);

  async function handleAdd(): Promise<void> {
    setUploading(true);
    try {
      await uploadPreTenderDocuments(projectId, files);
      toast("Documents added.", "ok");
      onAdded();
    } catch (error) {
      toast(messageOf(error), "error");
      setUploading(false);
    }
  }

  return (
    <div style={{ marginTop: 14 }}>
      <FileDropzone
        inputId="addFiles"
        listId="addFilesList"
        hint={`PDF, DOCX or XLSX · up to ${MAX_FILES} files · 50 MB each`}
        maxFiles={MAX_FILES}
        files={files}
        onChange={setFiles}
      />
      <div className="row" style={{ justifyContent: "flex-end", marginTop: 12 }}>
        <button
          className="btn btn--ghost"
          id="addDocs"
          type="button"
          disabled={uploading || files.length === 0}
          onClick={() => void handleAdd()}
        >
          Add documents
        </button>
      </div>
    </div>
  );
}
