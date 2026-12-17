# FAQ

## Does termfile need ncurses or any system library?

No. It uses the Python standard library `curses` module (usually
available on Linux) and nothing else. There are zero pip dependencies.

## Why doesn't the TUI start on my Windows machine?

Windows Python lacks `_curses`. termfile targets Linux servers; on
Windows you can still use every non-interactive feature (`--exec`,
`--list`, `--du`, `--checksum`, `--grep`, `--watch`, ...).

## How do I keep the trash when `rm` is used?

`use_trash = true` (the default) moves files to the freedesktop trash
instead of deleting. Restore with `:trash --restore <name>`.

## Can I use termfile in cron?

Yes. `--exec` and the one-shot flags exit with clean codes (0 success,
2 failure, 130 interrupt) and print only what a script needs.

## How do I add a shortcut for a command?

Define an alias in the config file:

```ini
[aliases]
d = ls
q = rm
```

## How do I resume a session?

`termfile -r` restores the previous session (tabs and directory). The session
state is written on exit, so a reconnect over SSH lands where you left off.

## Where does the trash live?

With `use_trash = true` (the default) deleted files go to the freedesktop
trash instead of being unlinked. `:trash --restore <name>` puts them back.

## What does `--watch` do?

It polls the given directory and prints `created:/modified:/removed:`
events for N cycles. Useful for cheap change detection without inotify.

## Are operations atomic?

Writes go through `ops.atomic.atomic_write` (temp file + rename).
Renames and moves are single syscalls. Nothing in termfile truncates a
file in place.

## Can I undo a mistake?

Yes. The TUI keeps an undo journal for the current session (`u` key).
Batch renames and bulk replacements are also journaled when run from
the TUI.
