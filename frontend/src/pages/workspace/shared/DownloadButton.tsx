/* A button that starts a file download. While the download runs it is disabled and reads "Preparing...". */
import { useState } from "react";
import { toast } from "../../../shared/toast";
import { messageOf } from "./errors";

interface DownloadButtonProps {
  className: string;
  label: string;
  onDownload: () => Promise<void>;
}

export function DownloadButton({ className, label, onDownload }: DownloadButtonProps) {
  const [pending, setPending] = useState(false);

  async function handleClick(): Promise<void> {
    setPending(true);
    try {
      await onDownload();
    } catch (error) {
      toast(messageOf(error), "error");
    } finally {
      setPending(false);
    }
  }

  return (
    <button type="button" className={className} disabled={pending} onClick={() => void handleClick()}>
      {pending ? "Preparing..." : label}
    </button>
  );
}
