# termfile

A terminal-based file manager for servers. Zero external dependencies,
pure Python, works over SSH.

`termfile` is a single-file-manager experience tuned for headless
servers: a curses interface for interactive use, a `--exec` scripting
mode for automation, and one-shot CLI flags for shell pipelines.

## Features

- Curses TUI: tabs, quick filter, preview panel, multi-select, undo
- Command palette (`:` prefix) with 40+ commands
- Scripting mode: `termfile --exec ":mkdir deploy; :cp app.py deploy/"`
- One-shot flags: `--list --json`, `--du`, `--checksum`, `--grep`, `--watch`
- Server utilities: trash + restore, log rotation, backups, checksum
  manifests, duplicate finder, empty-dir pruning, security audit
- No dependencies; runs on Linux servers out of the box

## Install

```sh
pip install termfile        # or
python -m pip install .     # from a checkout
```

## Quick start

```sh
termfile                    # open the TUI in the current directory
termfile /var/log          # open a specific directory
termfile -r                # restore the previous session
```

## Scripting

```sh
termfile --exec ":mkdir backup; :gzip app.log; :mv app.log.gz backup/"
termfile -f script.tf --exec ""   # run commands from a file
```

## One-shot flags

```sh
termfile --list --json /srv/app          # machine-readable listing
termfile --du /var                        # disk usage
termfile --checksum config.yaml           # sha256 of a file
termfile --grep "ERROR" /var/log          # content search
termfile --watch 5 /var/log               # poll for changes
termfile --completions bash > /etc/bash_completion.d/termfile
```

## Configuration

Settings live in `~/.config/termfile/termfile.conf`:

```ini
[general]
show_hidden = false
sort_mode = name
use_trash = true
preview_panel = false
```

Environment variables override the file (`TERMFILE_SHOW_HIDDEN=1`).

## Development

```sh
python -m pytest tests/ -q
```

See `docs/` for the command reference and architecture notes.
