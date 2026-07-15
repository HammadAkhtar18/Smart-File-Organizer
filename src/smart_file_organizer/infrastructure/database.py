from __future__ import annotations

import json
import sqlite3
from datetime import datetime
from pathlib import Path

from smart_file_organizer.domain.models import Operation, OperationKind, OperationStatus, PlannedChange


class SQLiteOperationRepository:
    def __init__(self, database_path: Path) -> None:
        database_path.parent.mkdir(parents=True, exist_ok=True)
        self._connection = sqlite3.connect(database_path, check_same_thread=False)
        self._connection.row_factory = sqlite3.Row
        self._connection.execute("PRAGMA journal_mode=WAL")
        self._connection.executescript("""
            CREATE TABLE IF NOT EXISTS operations (
                id INTEGER PRIMARY KEY, kind TEXT NOT NULL, status TEXT NOT NULL,
                created_at TEXT NOT NULL, changes_json TEXT NOT NULL, metadata_json TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS ignored_duplicates (digest TEXT PRIMARY KEY, created_at TEXT NOT NULL);
        """)
        self._connection.commit()

    def save(self, operation: Operation) -> Operation:
        changes = [{"source": str(c.source), "destination": str(c.destination) if c.destination else None,
                    "kind": c.kind.value, "reason": c.reason} for c in operation.changes]
        cursor = self._connection.execute(
            "INSERT INTO operations(kind,status,created_at,changes_json,metadata_json) VALUES(?,?,?,?,?)",
            (operation.kind.value, operation.status.value, operation.created_at.isoformat(), json.dumps(changes), json.dumps(operation.metadata)),
        )
        self._connection.commit()
        operation.id = cursor.lastrowid
        return operation

    def get(self, operation_id: int) -> Operation | None:
        row = self._connection.execute("SELECT * FROM operations WHERE id=?", (operation_id,)).fetchone()
        return self._to_operation(row) if row else None

    def recent(self, limit: int = 20) -> list[Operation]:
        rows = self._connection.execute("SELECT * FROM operations ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
        return [self._to_operation(row) for row in rows]

    def update(self, operation: Operation) -> None:
        self._connection.execute("UPDATE operations SET status=?, metadata_json=? WHERE id=?",
            (operation.status.value, json.dumps(operation.metadata), operation.id))
        self._connection.commit()

    def close(self) -> None:
        """Release the local database file, useful for tests and controlled shutdown."""
        self._connection.close()

    @staticmethod
    def _to_operation(row: sqlite3.Row) -> Operation:
        changes = [PlannedChange(Path(c["source"]), Path(c["destination"]) if c["destination"] else None,
                   OperationKind(c["kind"]), c["reason"]) for c in json.loads(row["changes_json"])]
        return Operation(row["id"], OperationKind(row["kind"]), changes, OperationStatus(row["status"]),
                         datetime.fromisoformat(row["created_at"]), json.loads(row["metadata_json"]))
