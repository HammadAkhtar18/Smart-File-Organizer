from __future__ import annotations
import csv
from pathlib import Path
from smart_file_organizer.domain.models import DuplicateGroup, FileRecord

class ReportService:
    def write_csv(self, path: Path, records: list[FileRecord]) -> None:
        with path.open("w", newline="", encoding="utf-8") as out:
            writer = csv.writer(out); writer.writerow(["Path", "Size", "Modified"])
            writer.writerows((str(r.path), r.size, r.modified_at.isoformat()) for r in records)
    def write_markdown(self, path: Path, records: list[FileRecord], duplicates: list[DuplicateGroup]) -> None:
        path.write_text(f"# Smart File Organizer Report\n\nFiles scanned: {len(records)}\n\nDuplicate groups: {len(duplicates)}\n", encoding="utf-8")
    def write_html(self, path: Path, records: list[FileRecord], duplicates: list[DuplicateGroup]) -> None:
        path.write_text(f"<h1>Smart File Organizer Report</h1><p>Files scanned: {len(records)}</p><p>Duplicate groups: {len(duplicates)}</p>", encoding="utf-8")
