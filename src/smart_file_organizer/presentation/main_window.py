from __future__ import annotations
from pathlib import Path
from PySide6.QtCore import Qt, QThreadPool
from PySide6.QtGui import QAction
from PySide6.QtWidgets import QApplication, QFileDialog, QMainWindow, QMessageBox, QStackedWidget, QStatusBar, QToolBar, QVBoxLayout, QWidget, QListWidget, QHBoxLayout
from smart_file_organizer.application.services import DuplicateService, OrganizationService, RenameService, ScanService, SearchService
from smart_file_organizer.domain.models import FileRecord, Operation
from smart_file_organizer.presentation.screens import DashboardScreen, DuplicateScreen, FilePreviewScreen, LargeFilesScreen, OrganizerScreen, RenameScreen, SearchScreen, SettingsScreen, UtilityScreen
from smart_file_organizer.presentation.workers import Worker

class MainWindow(QMainWindow):
    def __init__(self, scan: ScanService, organization: OrganizationService) -> None:
        super().__init__(); self.scan_service = scan; self.organization = organization; self.records: list[FileRecord] = []; self.pending: Operation | None = None; self.pool = QThreadPool.globalInstance()
        self.setWindowTitle("Smart File Organizer"); self.resize(1200, 760); self._build()
    def _build(self) -> None:
        toolbar = QToolBar("Actions"); self.addToolBar(toolbar); scan_action = QAction("Scan folders", self); scan_action.triggered.connect(self.choose_scan); toolbar.addAction(scan_action); undo = QAction("Undo last", self); undo.triggered.connect(self.undo_last); toolbar.addAction(undo)
        central = QWidget(); layout = QHBoxLayout(central); self.navigation = QListWidget(); self.navigation.addItems(["Dashboard", "Smart Organizer", "Duplicates", "Large Files", "Storage Analyzer", "Empty Folders", "File Search", "File Preview", "Folder Watcher", "Reports", "Batch Rename", "Settings"]); self.stack = QStackedWidget()
        self.dashboard = DashboardScreen(); self.organizer = OrganizerScreen(self.organization); self.duplicates = DuplicateScreen(DuplicateService()); self.large = LargeFilesScreen(); self.storage = UtilityScreen("Storage Analyzer", "Folder-size aggregation is available in the local StorageService; interactive treemap rendering can be added without changing core services."); self.empty = UtilityScreen("Empty Folder Cleaner", "Empty-folder detection is available in CleanupService. Review the preview before any deletion."); self.search = SearchScreen(SearchService()); self.file_preview = FilePreviewScreen(); self.watcher = UtilityScreen("Folder Watcher", "Watcher event integration is local-only and can be enabled per folder with watchdog."); self.reports = UtilityScreen("Reports", "ReportService exports local CSV, Markdown, and HTML scan summaries."); self.rename = RenameScreen(RenameService()); self.settings = SettingsScreen()
        for screen in [self.dashboard, self.organizer, self.duplicates, self.large, self.storage, self.empty, self.search, self.file_preview, self.watcher, self.reports, self.rename, self.settings]: self.stack.addWidget(screen)
        self.navigation.currentRowChanged.connect(self.stack.setCurrentIndex); self.navigation.setCurrentRow(0); self.organizer.operation_planned.connect(self.confirm_operation); self.rename.operation_planned.connect(self.confirm_operation)
        layout.addWidget(self.navigation, 1); layout.addWidget(self.stack, 5); self.setCentralWidget(central); self.setStatusBar(QStatusBar()); self.statusBar().showMessage("Ready — local-only mode")
    def choose_scan(self) -> None:
        folders = QFileDialog.getExistingDirectory(self, "Choose folder to scan")
        if folders: self.start_scan([Path(folders)])
    def start_scan(self, roots: list[Path]) -> None:
        self.statusBar().showMessage("Scanning in background…"); worker = Worker(lambda: self.scan_service.scan(roots)); worker.signals.finished.connect(self._scan_done); worker.signals.error.connect(lambda e: QMessageBox.critical(self, "Scan failed", e)); self.pool.start(worker)
    def _scan_done(self, records: object) -> None:
        self.records = records  # type: ignore[assignment]
        for screen in [self.organizer, self.duplicates, self.large, self.search, self.rename]: screen.set_records(self.records)
        self.dashboard.update_stats(self.records); self.statusBar().showMessage(f"Scan complete: {len(self.records):,} files")
    def confirm_operation(self, operation: Operation) -> None:
        self.pending = operation
        if not operation.changes: return QMessageBox.information(self, "Nothing to change", "The selected operation does not change any files.")
        if QMessageBox.question(self, "Confirm planned changes", f"Apply {len(operation.changes)} changes? A backup/undo record will be kept.") == QMessageBox.StandardButton.Yes:
            try: self.organization.execute(operation); self.statusBar().showMessage("Operation completed safely")
            except Exception as error: QMessageBox.critical(self, "Operation failed", str(error))
    def undo_last(self) -> None:
        recent = self.organization._repository.recent(1)
        if not recent: return
        try: self.organization.undo(recent[0].id or 0); self.statusBar().showMessage("Last operation undone")
        except Exception as error: QMessageBox.warning(self, "Cannot undo", str(error))
