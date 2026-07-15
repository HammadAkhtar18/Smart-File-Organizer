# Smart File Organizer

![Python](https://img.shields.io/badge/Python-3.13%2B-3776AB?logo=python&logoColor=white)
![PySide6](https://img.shields.io/badge/Desktop-PySide6-41CD52)
![Offline](https://img.shields.io/badge/Privacy-100%25%20offline-2E7D32)
![License](https://img.shields.io/badge/License-MIT-blue.svg)

Smart File Organizer is a privacy-first Windows desktop application for understanding, organizing, searching, and safely cleaning local files. It is designed around one non-negotiable rule: **your files stay on your computer**. The application makes no network requests, uses no cloud storage, APIs, telemetry, or AI models, and runs entirely from local Python, SQLite, and filesystem services.

It combines a modern PySide6 interface with a maintainable Clean Architecture core. Long-running file work happens away from the UI thread, while every potentially destructive change is planned, shown to the user, confirmed, backed up, logged, and made undoable.

## Features

### Dashboard and scanning

- Scan selected local folders without freezing the interface.
- Show total file count, total size, duplicate-group count, and recent scan state.
- Use a background worker model that keeps the UI responsive while large folders are indexed.
- Skip unreadable files and folders safely instead of failing an entire scan.

### Smart File Organizer

- Organize files into familiar categories: Images, Videos, Music, Documents, Archives, Programs, Code, PDFs, Spreadsheets, Presentations, and Other.
- Generate a complete change preview before anything is moved.
- Automatically avoid collisions by creating a unique destination name.
- Confirm operations explicitly, then undo completed moves from the local operation journal.

### Duplicate Finder

- Identify duplicate candidates by size before calculating content hashes.
- Verify same-content files with chunked SHA-256 hashing.
- Process hash work with a worker pool for better performance.
- Show duplicate groups and the individual local paths for human review.
- Never automatically delete a duplicate.

### Search, renaming, previews, and analysis

- Search by partial filename, extension, minimum size, or regular expression.
- Inspect a scan’s largest files.
- Batch-rename with prefixes, suffixes, sequential numbering, plain text replacement, or regular expressions.
- Preview images and text-based files including TXT, Markdown, JSON, CSV, Python, and log files without opening an external application.
- Provide local service foundations for empty-folder discovery, storage aggregation, and CSV/Markdown/HTML reports.

### Safety and privacy

- Preview and confirmation are required before move or rename operations.
- Every completed operation is written to a local SQLite journal.
- Delete workflows are designed to move items to an application backup location first, allowing restoration.
- Undo reverses completed moves, renames, and backup-based deletes.
- Common Windows system locations are protected from operations.
- Rotating local logs record operations and failures.
- No internet connection is required or used.

## Screens

The application provides a sidebar-driven workspace for:

- Dashboard
- Smart Organizer
- Duplicate Finder
- Large Files
- Storage Analyzer
- Empty Folder Cleaner
- File Search
- File Preview
- Folder Watcher
- Reports
- Batch Rename
- Settings

The core local services are intentionally separated from the interface, so additional visualizations such as a treemap and watchdog event timeline can be added without changing safety, storage, or file-operation logic.

## Architecture

```
src/smart_file_organizer/
├── domain/            # Immutable entities: records, operations, planned changes
├── application/       # Use cases, safety policy, repository/filesystem ports
├── infrastructure/    # SQLite, local filesystem, rotating logging adapters
├── presentation/      # PySide6 windows, screens, widgets, worker infrastructure
└── main.py            # Composition root and desktop entry point
```

The boundaries deliberately follow Clean Architecture:

1. **Domain** has no framework dependencies and describes the business state.
2. **Application** coordinates use cases through protocols/ports, enforcing the safety policy before mutations.
3. **Infrastructure** is the only layer that talks to SQLite and the local filesystem.
4. **Presentation** renders the interface and delegates long-running work to Qt background workers.

This design makes the project easy to test, extend, and package for distribution.

## Requirements

- Windows 10/11 recommended
- Python 3.13 or later
- PySide6
- watchdog

## Installation

```powershell
git clone https://github.com/HammadAkhtar18/Smart-File-Organizer.git
cd Smart-File-Organizer
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -e ".[dev]"
```

Run the desktop application:

```powershell
smart-file-organizer
```

Or run it directly from source:

```powershell
python -m smart_file_organizer.main
```

## Usage

1. Launch the application and choose **Scan folders** in the toolbar.
2. Select a folder that you own or manage; scanning happens locally in the background.
3. Choose **Smart Organizer**, select an output folder, and click **Preview by type**.
4. Review every planned path change. Click **Yes** only when it is correct.
5. Use **Undo last** from the toolbar if a completed move or rename needs to be reversed.
6. Open **Duplicates** to calculate SHA-256 duplicate groups, then manually decide what to retain.
7. Use **File Search**, **Large Files**, **Batch Rename**, and **File Preview** to continue managing the current local scan.

## Local data and safety

The application stores its own local state under:

```
%USERPROFILE%\.smart-file-organizer\
├── organizer.db       # SQLite operation journal
├── backups/           # Files retained for backup-based delete undo
└── logs/              # Rotating application logs
```

Smart File Organizer does not upload these files or communicate with a service. For important data, maintain your own normal system backup as well; no file-management program should be the sole copy of irreplaceable files.

## Development

Run checks:

```powershell
python -m compileall -q src tests
pytest
```

The test suite covers SHA-256 duplicate grouping, organization execution and undo, and search/rename planning. See the [developer guide](docs/DEVELOPER.md) and [architecture guide](docs/ARCHITECTURE.md) for extension guidance.

## Roadmap

- Add a native recycle-bin adapter for platform-specific delete recovery.
- Connect watchdog observers to the Folder Watcher timeline.
- Add interactive storage treemaps and export controls in the UI.
- Persist settings such as theme, exclusions, and default locations.
- Package signed installers for Windows.

## License

This project is available under the MIT License. Add a `LICENSE` file before public distribution if you intend to apply this license.
