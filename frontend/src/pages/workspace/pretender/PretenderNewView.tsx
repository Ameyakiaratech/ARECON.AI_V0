/* New pre-tender project (#/pretender/new). Creates the project, uploads its documents, then opens the project. */
import { useState, type FormEvent } from "react";
import { toast } from "../../../shared/toast";
import { messageOf } from "../shared/errors";
import { FileDropzone } from "../shared/FileDropzone";
import { ViewHeader } from "../shared/ViewHeader";
import type { Project } from "../types";
import { createProject, uploadPreTenderDocuments } from "./pretenderApi";

const MAX_FILES = 10;

export function PretenderNewView() {
  const [name, setName] = useState("");
  const [files, setFiles] = useState<File[]>([]);
  const [submitting, setSubmitting] = useState(false);

  async function handleSubmit(event: FormEvent<HTMLFormElement>): Promise<void> {
    event.preventDefault();
    const trimmedName = name.trim();
    if (!trimmedName) {
      toast("Enter a project name.", "error");
      return;
    }
    if (files.length === 0 || submitting) return;
    setSubmitting(true);

    let project: Project | null = null;
    try {
      project = await createProject(trimmedName);
      await uploadPreTenderDocuments(project.id, files);
      toast("Project created and documents uploaded.", "ok");
    } catch (error) {
      toast(messageOf(error), "error");
    }

    if (project) {
      window.location.hash = `#/pretender/project/${project.id}`;
    } else {
      setSubmitting(false);
    }
  }

  return (
    <>
      <ViewHeader
        eyebrow="Pre-tender"
        title="New pre-tender project"
        lead="Upload the public pre-tender documents: notice inviting tender, project brief, summary BOQ, drawings or corrigenda."
      />
      <form id="preForm" className="panel" noValidate onSubmit={(event) => void handleSubmit(event)}>
        <div className="field">
          <label htmlFor="projectName">Project name</label>
          <input
            className="input"
            id="projectName"
            maxLength={200}
            placeholder="for example, Mahad Colony Phase 2"
            value={name}
            onChange={(event) => setName(event.target.value)}
          />
        </div>
        <FileDropzone
          inputId="preFiles"
          listId="preFilesList"
          hint={`PDF, DOCX or XLSX · up to ${MAX_FILES} files · 50 MB each`}
          maxFiles={MAX_FILES}
          files={files}
          onChange={setFiles}
        />
        <div className="row" style={{ justifyContent: "flex-end", marginTop: 22 }}>
          <button
            className="btn btn--primary"
            id="preSubmit"
            type="submit"
            disabled={files.length === 0 || submitting}
          >
            {submitting ? "Uploading..." : "Create project and upload"}
          </button>
        </div>
      </form>
    </>
  );
}
