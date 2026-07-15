from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import StrEnum
from pathlib import Path
from typing import Any


class OperationKind(StrEnum):
    MOVE = "move"
    RENAME = "rename"
    DELETE = "delete"


class OperationStatus(StrEnum):
    PLANNED = "planned"
    COMPLETED = "completed"
    UNDONE = "undone"
    FAILED = "failed"


@dataclass(frozen=True, slots=True)
class FileRecord:
    path: Path
    size: int
    modified_at: datetime
    created_at: datetime | None = None
    sha256: str | None = None

    @property
    def extension(self) -> str:
        return self.path.suffix.lower()


@dataclass(frozen=True, slots=True)
class PlannedChange:
    source: Path
    destination: Path | None
    kind: OperationKind
    reason: str = ""


@dataclass(slots=True)
class Operation:
    id: int | None
    kind: OperationKind
    changes: list[PlannedChange]
    status: OperationStatus = OperationStatus.PLANNED
    created_at: datetime = field(default_factory=datetime.now)
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True, slots=True)
class DuplicateGroup:
    digest: str
    files: tuple[FileRecord, ...]

    @property
    def reclaimable_bytes(self) -> int:
        return sum(item.size for item in self.files[1:])
