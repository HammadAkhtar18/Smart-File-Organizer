from __future__ import annotations

import shutil
from collections.abc import Iterable, Iterator
from pathlib import Path


class LocalFileSystem:
    def move(self, source: Path, destination: Path) -> None:
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(source), str(destination))

    def delete_to_backup(self, source: Path, backup_root: Path) -> Path:
        backup_root.mkdir(parents=True, exist_ok=True)
        destination = self._unique_path(backup_root / source.name)
        shutil.move(str(source), str(destination))
        return destination

    def restore(self, backup: Path, destination: Path) -> None:
        self.move(backup, destination)

    def iter_files(self, roots: Iterable[Path], excluded: set[Path] = set()) -> Iterator[Path]:
        excluded = {p.resolve() for p in excluded if p.exists()}
        for root in roots:
            try:
                for path in root.rglob("*"):
                    try:
                        if any(parent in excluded for parent in (path, *path.parents)):
                            continue
                        if path.is_file() and not path.is_symlink():
                            yield path
                    except OSError:
                        continue
            except (OSError, PermissionError):
                continue

    @staticmethod
    def _unique_path(candidate: Path) -> Path:
        if not candidate.exists(): return candidate
        return candidate.with_stem(f"{candidate.stem} (backup)")
