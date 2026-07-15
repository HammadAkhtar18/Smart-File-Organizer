from __future__ import annotations

import hashlib
import logging
import os
import re
from collections import defaultdict
from collections.abc import Callable, Iterable
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path

from smart_file_organizer.application.ports import FileSystem, OperationRepository
from smart_file_organizer.domain.models import DuplicateGroup, FileRecord, Operation, OperationKind, OperationStatus, PlannedChange

LOG = logging.getLogger(__name__)
SYSTEM_ROOTS = {Path(os.environ.get("SystemRoot", "C:/Windows")).resolve(), Path("C:/Program Files").resolve(), Path("C:/Program Files (x86)").resolve()}
EXTENSIONS = {"Images": {".jpg", ".jpeg", ".png", ".gif", ".webp", ".bmp"}, "Videos": {".mp4", ".mkv", ".avi", ".mov"}, "Music": {".mp3", ".wav", ".flac", ".m4a"}, "Documents": {".doc", ".docx", ".txt", ".md", ".rtf"}, "Archives": {".zip", ".rar", ".7z", ".tar", ".gz"}, "Programs": {".exe", ".msi", ".bat"}, "Code": {".py", ".js", ".ts", ".java", ".cpp", ".html", ".css"}, "PDFs": {".pdf"}, "Spreadsheets": {".csv", ".xls", ".xlsx"}, "Presentations": {".ppt", ".pptx"}}


class SafetyPolicy:
    def validate(self, changes: Iterable[PlannedChange]) -> None:
        for change in changes:
            resolved = change.source.resolve()
            if any(root == resolved or root in resolved.parents for root in SYSTEM_ROOTS):
                raise PermissionError(f"System location is protected: {change.source}")
            if change.destination and change.destination.exists() and change.destination.resolve() != resolved:
                raise FileExistsError(f"Destination already exists: {change.destination}")


class ScanService:
    def __init__(self, fs: FileSystem) -> None: self._fs = fs
    def scan(self, roots: Iterable[Path], excluded: set[Path] = set(), cancel: Callable[[], bool] = lambda: False) -> list[FileRecord]:
        records = []
        for path in self._fs.iter_files(roots, excluded):
            if cancel(): break
            try:
                stat = path.stat()
                records.append(FileRecord(path, stat.st_size, datetime.fromtimestamp(stat.st_mtime), datetime.fromtimestamp(stat.st_ctime)))
            except OSError: continue
        return records


class DuplicateService:
    def find(self, records: Iterable[FileRecord], workers: int = 4, cancel: Callable[[], bool] = lambda: False) -> list[DuplicateGroup]:
        by_size: dict[int, list[FileRecord]] = defaultdict(list)
        for record in records: by_size[record.size].append(record)
        candidates = [r for group in by_size.values() if len(group) > 1 for r in group]
        def hashed(record: FileRecord) -> FileRecord:
            digest = hashlib.sha256()
            with record.path.open("rb") as file:
                for chunk in iter(lambda: file.read(1024 * 1024), b""):
                    if cancel(): break
                    digest.update(chunk)
            return FileRecord(record.path, record.size, record.modified_at, record.created_at, digest.hexdigest())
        with ThreadPoolExecutor(max_workers=workers) as executor: hashed_records = list(executor.map(hashed, candidates))
        groups: dict[str, list[FileRecord]] = defaultdict(list)
        for record in hashed_records:
            if not cancel(): groups[record.sha256 or ""].append(record)
        return [DuplicateGroup(key, tuple(value)) for key, value in groups.items() if len(value) > 1]


class OrganizationService:
    def __init__(self, fs: FileSystem, repository: OperationRepository, safety: SafetyPolicy, backup_root: Path) -> None:
        self._fs, self._repository, self._safety, self._backup_root = fs, repository, safety, backup_root
    def plan_by_type(self, files: Iterable[FileRecord], target: Path) -> Operation:
        changes = []
        for record in files:
            category = next((name for name, suffixes in EXTENSIONS.items() if record.extension in suffixes), "Other")
            destination = self._unique_destination(target / category / record.path.name)
            if record.path.resolve() != destination.resolve(): changes.append(PlannedChange(record.path, destination, OperationKind.MOVE, category))
        return Operation(None, OperationKind.MOVE, changes)
    def execute(self, operation: Operation) -> Operation:
        self._safety.validate(operation.changes)
        operation = self._repository.save(operation)
        backups: dict[str, str] = {}
        try:
            for change in operation.changes:
                if change.kind == OperationKind.DELETE:
                    backups[str(change.source)] = str(self._fs.delete_to_backup(change.source, self._backup_root / str(operation.id)))
                else: self._fs.move(change.source, change.destination)  # type: ignore[arg-type]
            operation.metadata["backups"] = backups; operation.status = OperationStatus.COMPLETED
        except Exception:
            operation.status = OperationStatus.FAILED; LOG.exception("Operation %s failed", operation.id); raise
        finally: self._repository.update(operation)
        return operation
    def undo(self, operation_id: int) -> Operation:
        operation = self._repository.get(operation_id)
        if not operation or operation.status != OperationStatus.COMPLETED: raise ValueError("Operation cannot be undone")
        for change in reversed(operation.changes):
            if change.kind == OperationKind.DELETE:
                backup = Path(operation.metadata["backups"][str(change.source)]); self._fs.restore(backup, change.source)
            else: self._fs.move(change.destination, change.source)  # type: ignore[arg-type]
        operation.status = OperationStatus.UNDONE; self._repository.update(operation); return operation
    @staticmethod
    def _unique_destination(destination: Path) -> Path:
        if not destination.exists(): return destination
        index = 1
        while True:
            candidate = destination.with_stem(f"{destination.stem} ({index})")
            if not candidate.exists(): return candidate
            index += 1


class RenameService:
    def plan(self, files: Iterable[FileRecord], prefix: str = "", suffix: str = "", replace: tuple[str, str] | None = None, regex: tuple[str, str] | None = None, numbered: bool = False) -> Operation:
        changes = []
        for index, record in enumerate(files, 1):
            stem = record.path.stem
            if replace: stem = stem.replace(*replace)
            if regex: stem = re.sub(*regex, stem)
            if numbered: stem = f"{index:03d} {stem}"
            destination = record.path.with_name(f"{prefix}{stem}{suffix}{record.path.suffix}")
            if destination != record.path: changes.append(PlannedChange(record.path, destination, OperationKind.RENAME, "batch rename"))
        return Operation(None, OperationKind.RENAME, changes)


class SearchService:
    def search(self, records: Iterable[FileRecord], query: str = "", extension: str = "", min_size: int = 0, regex: bool = False) -> list[FileRecord]:
        matcher = re.compile(query, re.I) if regex and query else None
        return [r for r in records if r.size >= min_size and (not extension or r.extension == extension.lower()) and (not query or (bool(matcher.search(r.path.name)) if matcher else query.lower() in r.path.name.lower()))]


class CleanupService:
    def find_empty_folders(self, roots: Iterable[Path]) -> list[Path]:
        empty: list[Path] = []
        for root in roots:
            try:
                empty.extend(path for path in root.rglob("*") if path.is_dir() and not any(path.iterdir()))
            except (PermissionError, OSError):
                continue
        return sorted(empty, key=lambda path: len(path.parts), reverse=True)


class StorageService:
    def folder_sizes(self, roots: Iterable[Path]) -> dict[Path, int]:
        totals: dict[Path, int] = defaultdict(int)
        for root in roots:
            try:
                for path in root.rglob("*"):
                    if path.is_file():
                        size = path.stat().st_size
                        for parent in path.parents:
                            if root in (parent, *parent.parents): totals[parent] += size
            except (PermissionError, OSError):
                continue
        return dict(totals)
