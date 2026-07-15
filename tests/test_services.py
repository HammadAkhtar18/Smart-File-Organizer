from datetime import datetime
from pathlib import Path
from smart_file_organizer.application.services import DuplicateService, OrganizationService, RenameService, SafetyPolicy, SearchService
from smart_file_organizer.domain.models import FileRecord
from smart_file_organizer.infrastructure.database import SQLiteOperationRepository
from smart_file_organizer.infrastructure.filesystem import LocalFileSystem

def records(tmp_path: Path) -> list[FileRecord]:
    (tmp_path / "photo.jpg").write_bytes(b"same")
    (tmp_path / "copy.jpg").write_bytes(b"same")
    (tmp_path / "notes.txt").write_text("hello")
    now = datetime.now()
    return [FileRecord(path, path.stat().st_size, now) for path in tmp_path.iterdir()]

def test_duplicate_finder_groups_same_content(tmp_path: Path) -> None:
    groups = DuplicateService().find(records(tmp_path))
    assert len(groups) == 1
    assert {item.path.name for item in groups[0].files} == {"photo.jpg", "copy.jpg"}

def test_organization_executes_and_undoes(tmp_path: Path) -> None:
    source = tmp_path / "photo.jpg"; source.write_bytes(b"x"); record = FileRecord(source, 1, datetime.now())
    repo = SQLiteOperationRepository(tmp_path / "state.db"); service = OrganizationService(LocalFileSystem(), repo, SafetyPolicy(), tmp_path / "backups")
    operation = service.plan_by_type([record], tmp_path / "organized")
    completed = service.execute(operation)
    destination = tmp_path / "organized" / "Images" / "photo.jpg"
    assert destination.exists() and not source.exists()
    service.undo(completed.id or 0)
    assert source.exists() and not destination.exists()
    repo.close()

def test_rename_and_search(tmp_path: Path) -> None:
    data = records(tmp_path)
    operation = RenameService().plan(data, prefix="new_")
    assert all(change.destination.name.startswith("new_") for change in operation.changes)
    found = SearchService().search(data, query="notes", extension=".txt")
    assert [item.path.name for item in found] == ["notes.txt"]
