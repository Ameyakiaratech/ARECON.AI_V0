/* Report downloads for an approved tender. Each download makes a new version in the tender's output folder. */
import { toast } from "../../../shared/toast";
import { DownloadButton } from "../shared/DownloadButton";
import type { Tender } from "../types";
import { downloadTenderReport } from "./tenderApi";

export function ReportPanel({ tender }: { tender: Tender }) {
  async function download(format: "pdf" | "docx"): Promise<void> {
    await downloadTenderReport(tender.id, format);
    toast("Report downloaded. A copy is filed in the tender folder.", "ok");
  }

  return (
    <section className="panel">
      <div className="between">
        <div>
          <b>Reports</b>
          <div className="small muted" style={{ marginTop: 4 }}>
            {`Approved by ${tender.approved_by || "a reviewer"}. Each download creates a new version in the tender's output folder.`}
          </div>
        </div>
        <div className="row">
          <DownloadButton className="btn btn--ghost btn--sm" label="Download PDF" onDownload={() => download("pdf")} />
          <DownloadButton className="btn btn--ghost btn--sm" label="Download DOCX" onDownload={() => download("docx")} />
        </div>
      </div>
    </section>
  );
}
