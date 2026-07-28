# Architecture

`termfile` is organized around a strict separation between testable
pure logic and the curses rendering layer. Every module is importable
on any platform; curses is only imported lazily inside the TUI modules.

## Package layout

```
src/termfile/
  cli.py            Argument parsing and top-level dispatch
  cli_complete.py   Shell completion script generation
  core/             Pure logic: listing, sorting, commands, scripting
    commands.py     Command palette parser + executor (the heart)
    scripting.py    --exec script engine
    oneshot.py      One-shot CLI outputs (JSON, plain text)
    listing.py      Directory listing and Entry model
    sorting.py      Sort strategies
    filters.py      Hidden/glob filtering
    errors.py       Exception hierarchy
    inspect.py      File inspection summaries
    dircmp.py       Directory comparison reports
    textcmds.py     Text inspection (wc, head, tail, cat)
    symlinks.py     Symlink helpers
  config/           Settings, aliases, bookmarks, history, sessions
  ops/              File operations: copy, move, delete, trash, chmod,
                    chown, batch rename, atomic writes, fast copy,
                    buffers, journal (undo), selection, mirror, dupes,
                    trash restore, conflicts, timestamps, linkops
  ui/               TUI state + rendering
    model.py        FileListModel: pure state, no curses
    app.py          Main curses application
    view.py         Rendering helpers
    keymap.py       Key binding resolution
    prompt.py       Input state machine
    pager.py        Internal text pager
    tabs.py         Tab set
    columns.py      Detail column rendering
    statusbar.py    Status line builders
    preview.py      Text preview logic
    filterbox.py    Type-ahead filter state
    rename_batch.py Batch rename plan builder
  utils/            Independent helpers: humanize, du, search, grep,
                    archives, checksum, diff, cleanup, rotating,
                    security, manifest, watcher, backup, compress,
                    fsinfo, report, emptydirs, locking, textbulk,
                    tree, filetype
```

## Design rules

1. **No dependencies.** The whole project uses only the standard
   library, so it works on any minimal server Python install.
2. **Curses is lazy.** Importing `termfile` or any `core`/`ops`/`utils`
   module must never import curses.
3. **Everything is testable.** Pure functions over `Path` objects; the
   TUI state machine is tested with a fake screen.
4. **Atomic writes.** Anything that rewrites a file goes through
   `ops.atomic.atomic_write` so a crash never leaves a half-written file.

## Command flow

A raw line like `:gzip app.log` goes through:

1. `expand_aliases()` — expand configured alias tokens
2. `parse_command()` — split with `shlex`, validate against `COMMANDS`
3. `execute()` — dispatch to the matching operation, notify the caller

The same path serves the TUI `:` prompt, `--exec` scripts, and tests.

## Testing

Tests live in `tests/` and run with plain pytest:

```sh
PYTHONPATH=src python -m pytest tests/ -q
```

Windows-hosted development is supported: tests that exercise POSIX
permission bits or symlinks are skipped on Windows, since the project
targets Linux servers.
