# Changelog

All notable changes to termfile are tracked here.

## [Unreleased]

### Added

- Curses TUI with tabs, quick filter, preview panel, multi-select,
  detail columns, and internal pager.
- Command palette with 40+ commands: navigation, file operations,
  text inspection, search, maintenance, and server utilities.
- Scripting mode (`--exec`) with alias expansion and line continuation.
- One-shot CLI flags: `--list`, `--json`, `--du`, `--checksum`,
  `--grep`, `--watch`, `--completions`.
- Server utilities: freedesktop trash with restore, log rotation,
  old-file pruning, tar backups, checksum manifests, duplicate finder,
  empty-directory pruning, security audit, directory compare/mirror.
- Reflink-aware fast copy (FICLONE, copy_file_range, stream fallback).
- Atomic writes, undo journal, session persistence, batch rename.
- Config validation, shell completion scripts, man page.

### Changed

- `--checksum` accepts `--json` and emits `{"path", "algorithm", "digest"}`.
- Type sort groups entries by kind: dir, file, link, block, char, fifo, socket.

### Fixed

- Checksumming a directory now fails with a clear "is a directory" error.
- Symbolic mode field packing in chmod.
- Windows path handling in command parsing and tests.
- Tar extraction uses the data filter (CVE-safe default).
