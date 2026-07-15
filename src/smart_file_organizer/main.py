from __future__ import annotations
import sys
from pathlib import Path
from PySide6.QtWidgets import QApplication
from smart_file_organizer.application.services import OrganizationService, SafetyPolicy, ScanService
from smart_file_organizer.infrastructure.database import SQLiteOperationRepository
from smart_file_organizer.infrastructure.filesystem import LocalFileSystem
from smart_file_organizer.infrastructure.logging import configure_logging
from smart_file_organizer.presentation.main_window import MainWindow

def main() -> int:
    base = Path.home() / ".smart-file-organizer"; configure_logging(base / "logs"); fs = LocalFileSystem(); repository = SQLiteOperationRepository(base / "organizer.db")
    app = QApplication(sys.argv); window = MainWindow(ScanService(fs), OrganizationService(fs, repository, SafetyPolicy(), base / "backups")); window.show()
    exit_code = app.exec(); repository.close(); return exit_code
if __name__ == "__main__": raise SystemExit(main())
