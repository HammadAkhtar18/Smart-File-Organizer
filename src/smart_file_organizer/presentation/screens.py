from __future__ import annotations
from pathlib import Path
from PySide6.QtCore import Signal
from PySide6.QtWidgets import QComboBox, QFileDialog, QFormLayout, QHBoxLayout, QLabel, QLineEdit, QMessageBox, QPushButton, QVBoxLayout, QWidget
from smart_file_organizer.application.services import DuplicateService, OrganizationService, RenameService, SearchService
from smart_file_organizer.domain.models import DuplicateGroup, FileRecord, Operation
from smart_file_organizer.presentation.widgets import ChangePreview, RecordsTable
from smart_file_organizer.presentation.widgets import PreviewPanel

class DashboardScreen(QWidget):
    def __init__(self) -> None:
        super().__init__(); self.total = QLabel("0"); self.folders = QLabel("—"); self.duplicates = QLabel("0"); self.storage = QLabel("0 B")
        layout = QVBoxLayout(self); layout.addWidget(QLabel("Dashboard")); cards = QHBoxLayout()
        for title, value in [("Total Files", self.total), ("Folders", self.folders), ("Duplicate Groups", self.duplicates), ("Storage", self.storage)]:
            box = QVBoxLayout(); box.addWidget(QLabel(title)); box.addWidget(value); cards.addLayout(box)
        layout.addLayout(cards); layout.addWidget(QLabel("Run a scan from Smart Organizer to populate this dashboard.")); layout.addStretch()
    def update_stats(self, records: list[FileRecord], duplicate_groups: list[DuplicateGroup] = []) -> None:
        self.total.setText(f"{len(records):,}"); self.duplicates.setText(f"{len(duplicate_groups):,}"); self.storage.setText(f"{sum(r.size for r in records) / 1_048_576:.1f} MB")

class OrganizerScreen(QWidget):
    operation_planned = Signal(object)
    def __init__(self, organization: OrganizationService) -> None:
        super().__init__(); self.organization = organization; self.records: list[FileRecord] = []
        layout = QVBoxLayout(self); controls = QHBoxLayout(); self.target = QLineEdit(); browse = QPushButton("Target folder…"); plan = QPushButton("Preview by type")
        controls.addWidget(QLabel("Organize into:")); controls.addWidget(self.target); controls.addWidget(browse); controls.addWidget(plan); layout.addLayout(controls); self.preview = ChangePreview(); layout.addWidget(self.preview)
        browse.clicked.connect(self._browse); plan.clicked.connect(self._plan)
    def set_records(self, records: list[FileRecord]) -> None: self.records = records
    def _browse(self) -> None:
        if chosen := QFileDialog.getExistingDirectory(self, "Choose organization target"): self.target.setText(chosen)
    def _plan(self) -> None:
        if not self.target.text(): return QMessageBox.warning(self, "Target required", "Select a target folder first.")
        operation = self.organization.plan_by_type(self.records, Path(self.target.text())); self.preview.set_changes(operation.changes); self.operation_planned.emit(operation)

class DuplicateScreen(QWidget):
    def __init__(self, duplicates: DuplicateService) -> None:
        super().__init__(); self.service = duplicates; self.records: list[FileRecord] = []; self.groups: list[DuplicateGroup] = []
        layout = QVBoxLayout(self); self.find_button = QPushButton("Find duplicates in current scan"); self.table = RecordsTable(); layout.addWidget(self.find_button); layout.addWidget(self.table); self.find_button.clicked.connect(self._find)
    def set_records(self, records: list[FileRecord]) -> None: self.records = records
    def _find(self) -> None:
        self.groups = self.service.find(self.records); self.table.set_records([record for group in self.groups for record in group.files]); self.find_button.setText(f"{len(self.groups)} duplicate groups found")

class SearchScreen(QWidget):
    def __init__(self, search: SearchService) -> None:
        super().__init__(); self.service = search; self.records: list[FileRecord] = []
        layout = QVBoxLayout(self); line = QHBoxLayout(); self.query = QLineEdit(placeholderText="Instant filename search"); self.extension = QLineEdit(placeholderText=".pdf"); button = QPushButton("Search"); line.addWidget(self.query); line.addWidget(self.extension); line.addWidget(button); self.table = RecordsTable(); layout.addLayout(line); layout.addWidget(self.table); button.clicked.connect(self._search)
    def set_records(self, records: list[FileRecord]) -> None: self.records = records
    def _search(self) -> None: self.table.set_records(self.service.search(self.records, self.query.text(), self.extension.text()))

class RenameScreen(QWidget):
    operation_planned = Signal(object)
    def __init__(self, renamer: RenameService) -> None:
        super().__init__(); self.renamer = renamer; self.records: list[FileRecord] = []
        layout = QVBoxLayout(self); form = QFormLayout(); self.prefix = QLineEdit(); self.suffix = QLineEdit(); self.number = QComboBox(); self.number.addItems(["Keep names", "Add sequence"]); form.addRow("Prefix", self.prefix); form.addRow("Suffix", self.suffix); form.addRow("Numbering", self.number); button = QPushButton("Preview rename"); layout.addLayout(form); layout.addWidget(button); self.preview = ChangePreview(); layout.addWidget(self.preview); button.clicked.connect(self._plan)
    def set_records(self, records: list[FileRecord]) -> None: self.records = records
    def _plan(self) -> None:
        operation = self.renamer.plan(self.records, self.prefix.text(), self.suffix.text(), numbered=self.number.currentIndex() == 1); self.preview.set_changes(operation.changes); self.operation_planned.emit(operation)

class LargeFilesScreen(QWidget):
    def __init__(self) -> None:
        super().__init__(); self.records: list[FileRecord] = []; layout = QVBoxLayout(self); layout.addWidget(QLabel("Largest files")); self.table = RecordsTable(); layout.addWidget(self.table)
    def set_records(self, records: list[FileRecord]) -> None: self.records = sorted(records, key=lambda r: r.size, reverse=True); self.table.set_records(self.records[:500])

class FilePreviewScreen(QWidget):
    def __init__(self) -> None:
        super().__init__(); layout = QVBoxLayout(self); self.path = QLineEdit(placeholderText="Path to a local image or text file"); button = QPushButton("Preview"); self.preview = PreviewPanel(); layout.addWidget(self.path); layout.addWidget(button); layout.addWidget(self.preview); button.clicked.connect(lambda: self.preview.preview(Path(self.path.text())))

class UtilityScreen(QWidget):
    """Honest local placeholders for specialized, scan-driven utilities."""
    def __init__(self, title: str, description: str) -> None:
        super().__init__(); layout = QVBoxLayout(self); layout.addWidget(QLabel(title)); layout.addWidget(QLabel(description)); layout.addStretch()

class SettingsScreen(QWidget):
    def __init__(self) -> None:
        super().__init__(); layout = QFormLayout(self); self.theme = QComboBox(); self.theme.addItems(["System", "Light", "Dark"]); self.exclusions = QLineEdit(); self.backup = QLineEdit(); layout.addRow("Theme", self.theme); layout.addRow("Scan exclusions", self.exclusions); layout.addRow("Backup location", self.backup); layout.addRow(QLabel("Settings are stored locally; cloud synchronization is never used."))
