/* Delete confirmation. The delete button stays disabled until the typed name matches the project name exactly.
   Escape and a click on the backdrop close the dialog. */
import { useEffect, useState } from "react";
import { createPortal } from "react-dom";
import { toast } from "../../../shared/toast";
import { messageOf } from "../shared/errors";
import type { Project } from "../types";
import { deleteProject } from "./pretenderApi";

interface DeleteProjectDialogProps {
  project: Project;
  onClose: () => void;
  onDeleted: () => void;
}

export function DeleteProjectDialog({ project, onClose, onDeleted }: DeleteProjectDialogProps) {
  const [typed, setTyped] = useState("");
  const [deleting, setDeleting] = useState(false);
  const matches = typed === project.name;

  useEffect(() => {
    function handleKey(event: KeyboardEvent): void {
      if (event.key === "Escape") onClose();
    }
    document.addEventListener("keydown", handleKey);
    return () => document.removeEventListener("keydown", handleKey);
  }, [onClose]);

  async function handleDelete(): Promise<void> {
    if (!matches) return;
    setDeleting(true);
    try {
      await deleteProject(project.id, typed);
      toast("Project deleted.", "ok");
      onDeleted();
    } catch (error) {
      toast(messageOf(error), "error");
      setDeleting(false);
    }
  }

  return createPortal(
    <div
      className="pre-modal-backdrop"
      onClick={(event) => {
        if (event.target === event.currentTarget) onClose();
      }}
    >
      <div className="panel pre-modal" role="dialog" aria-modal="true" aria-labelledby="preDeleteTitle">
        <h2 id="preDeleteTitle" style={{ marginBottom: 8 }}>
          Delete pre-tender project
        </h2>
        <p className="small muted">
          This permanently deletes <b>{project.name}</b> with its documents, analysis runs, answers and snapshot PDFs.
          It cannot be undone.
        </p>
        <div className="field" style={{ marginTop: 14 }}>
          <label htmlFor="preDeleteName">Type the project name to confirm</label>
          <input
            className="input"
            id="preDeleteName"
            autoComplete="off"
            autoFocus
            value={typed}
            onChange={(event) => setTyped(event.target.value)}
          />
        </div>
        <div className="row" style={{ justifyContent: "flex-end", gap: 10, marginTop: 18 }}>
          <button className="btn btn--ghost" id="preDeleteCancel" type="button" onClick={onClose}>
            Cancel
          </button>
          <button
            className="btn btn--danger"
            id="preDeleteConfirm"
            type="button"
            disabled={!matches || deleting}
            onClick={() => void handleDelete()}
          >
            {deleting ? "Deleting..." : "Delete project"}
          </button>
        </div>
      </div>
    </div>,
    document.body,
  );
}
