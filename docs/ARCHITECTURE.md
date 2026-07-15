# Architecture

The project follows Clean Architecture from the center outward:

- `domain` contains immutable file records, planned changes, operations, and duplicate groups.
- `application` contains use cases and ports. `SafetyPolicy` is applied before every operation.
- `infrastructure` adapts local filesystem, SQLite, and rotating file logging.
- `presentation` contains PySide6 screens and `QRunnable` workers, keeping filesystem scanning off the UI thread.

SQLite is the operation journal. File content hashing uses chunked SHA-256 and a worker pool. Files are size-bucketed before hashing to avoid unnecessary reads. The filesystem adapter is deliberately the only layer that mutates paths.
