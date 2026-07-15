# Developer Documentation

Use `pytest` for the fast service tests. Add new use cases inside `application` behind a port when they depend on external state. Keep Qt widgets focused on rendering and user interaction; run long work with `presentation.workers.Worker` and return to the UI thread through signals.

For a production distribution, package with PyInstaller, code-sign the executable, add platform-specific recycle-bin adapters, and extend the watcher adapter using watchdog's `Observer`.
