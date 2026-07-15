from __future__ import annotations
from pathlib import Path
from PySide6.QtCore import Qt
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import QLabel, QPlainTextEdit, QStackedWidget, QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget
from smart_file_organizer.domain.models import FileRecord, PlannedChange

class RecordsTable(QTableWidget):
    def __init__(self) -> None:
        super().__init__(0, 3); self.setHorizontalHeaderLabels(["Name", "Path", "Size"]); self.horizontalHeader().setStretchLastSection(True)
        self.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows); self.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
    def set_records(self, records: list[FileRecord]) -> None:
        self.setRowCount(len(records))
        for row, record in enumerate(records):
            self.setItem(row, 0, QTableWidgetItem(record.path.name)); self.setItem(row, 1, QTableWidgetItem(str(record.path))); self.setItem(row, 2, QTableWidgetItem(f"{record.size:,}"))

class ChangePreview(QTableWidget):
    def __init__(self) -> None:
        super().__init__(0, 3); self.setHorizontalHeaderLabels(["Action", "Source", "Destination"]); self.horizontalHeader().setStretchLastSection(True)
    def set_changes(self, changes: list[PlannedChange]) -> None:
        self.setRowCount(len(changes))
        for row, change in enumerate(changes):
            self.setItem(row, 0, QTableWidgetItem(change.kind.value.title())); self.setItem(row, 1, QTableWidgetItem(str(change.source))); self.setItem(row, 2, QTableWidgetItem(str(change.destination or "Backup")))

class PreviewPanel(QWidget):
    def __init__(self) -> None:
        super().__init__(); self.stack = QStackedWidget(); self.image = QLabel(alignment=Qt.AlignmentFlag.AlignCenter); self.text = QPlainTextEdit(readOnly=True); self.stack.addWidget(self.image); self.stack.addWidget(self.text)
        layout = QVBoxLayout(self); layout.addWidget(self.stack)
    def preview(self, path: Path) -> None:
        if path.suffix.lower() in {".png", ".jpg", ".jpeg", ".gif", ".bmp", ".webp"}:
            self.image.setPixmap(QPixmap(str(path)).scaled(700, 500, Qt.AspectRatioMode.KeepAspectRatio)); self.stack.setCurrentWidget(self.image)
        elif path.suffix.lower() in {".txt", ".md", ".json", ".csv", ".py", ".log"}:
            self.text.setPlainText(path.read_text(encoding="utf-8", errors="replace")[:1_000_000]); self.stack.setCurrentWidget(self.text)
        else: self.text.setPlainText("Preview is available for images and text-based formats."); self.stack.setCurrentWidget(self.text)
