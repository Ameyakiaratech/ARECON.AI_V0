"""Output folders: one folder per tender, named after the tender, holding its reports and analysis.

    output/
      <Tender name>/
        report_v1.pdf | report_v1.docx
        analysis_v1.xlsx
        analysis_v1.json

Files are written as plain (decrypted) copies for the team. The encrypted originals stay in the
database history (GridFS), so this folder can be regenerated at any time.
"""

import logging
import re
from pathlib import Path

logger = logging.getLogger(__name__)
MAX_FOLDER_LENGTH = 80
_UNSAFE = re.compile(r"[^A-Za-z0-9 ._()\-]+")


def folder_name_for(tender_name: str) -> str:
    cleaned = _UNSAFE.sub("_", tender_name).strip(" ._")
    collapsed = re.sub(r"_+", "_", cleaned)
    return (collapsed[:MAX_FOLDER_LENGTH].rstrip(" ._")) or "tender"


class OutputWriter:
    def __init__(self, root: Path) -> None:
        self._root = root.resolve()

    @property
    def root(self) -> Path:
        return self._root

    def choose_folder(self, tender_name: str, tender_id: str) -> str:
        """Use the tender name; if another tender already owns that folder, add a short id suffix."""
        base = folder_name_for(tender_name)
        if (self._root / base).exists():
            return f"{base}_{tender_id[:8]}"
        return base

    def remove_subfolder(self, folder: str, subfolder: str) -> None:
        """Deletes one subfolder of a tender or project folder, and only inside the output root."""
        import shutil

        target = (self._root / folder / subfolder).resolve()
        if self._root not in target.parents:
            raise ValueError("output folder escapes the output root")
        if not target.exists():
            return
        try:
            shutil.rmtree(target)
        except OSError:
            # The output copy can be regenerated from the database, and a locked folder (for example, one
            # synced by OneDrive) must not fail a delete whose database records are already removed.
            logger.warning("could not remove output folder", extra={"path": str(target)})

    def write(self, folder: str, files: dict[str, bytes]) -> list[str]:
        target = (self._root / folder).resolve()
        if self._root not in target.parents:
            raise ValueError("output folder escapes the output root")
        target.mkdir(parents=True, exist_ok=True)
        written: list[str] = []
        for name, content in files.items():
            path = target / Path(name).name
            path.write_bytes(content)
            written.append(str(path.relative_to(self._root)))
        return written
