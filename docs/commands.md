# Command reference

Every command is available in the TUI via `:` and in `--exec` scripts.
`termfile --exec ":help"` prints the full list.

## Navigation

| Command | Description |
| --- | --- |
| `cd [path]` | Change directory (`..` goes up) |
| `bookmark add\|remove <path>` | Manage persistent bookmarks |
| `history` | Show command history |

## File operations

| Command | Description |
| --- | --- |
| `mkdir path` | Create a directory (parents included) |
| `touch path` | Create an empty file |
| `cp src dst` | Copy a file |
| `mv src dst` | Move a file (cross-device safe) |
| `rm path...` | Delete (uses trash when enabled) |
| `rename old new` | Rename a file |
| `brename pattern [glob]` | Batch rename with `{n}` or `s/old/new/` |
| `chmod mode path` | Change permissions (octal or symbolic) |
| `chown user:group path` | Change ownership |
| `ln target link` | Create a symlink |
| `atomic file text...` | Atomically write a file |
| `gzip path` / `gunzip path` | Compress / decompress |
| `split file lines` / `join dest files...` | Split and join text files |
| `eol file [lf\|crlf]` | Normalize line endings |

## Inspection

| Command | Description |
| --- | --- |
| `ls [path]` | List directory contents |
| `du [path]` | Disk usage |
| `df [path]` | Filesystem free space |
| `top [limit]` | Largest subdirectories |
| `report [path] [--json\|--csv]` | Directory statistics |
| `inspect path` | Detailed file summary |
| `sha256 path` | File checksum |
| `wc / head / tail / cat` | Text inspection |
| `diff a b` | Unified diff |
| `mtime path [epoch]` | Show or set mtime |
| `age path` | Seconds since last modification |
| `perms path` | Permission summary |
| `audit [path]` | Security scan (world-writable, SUID...) |
| `manifest [path]` / `verify [path]` | Checksum manifest create/verify |

## Search

| Command | Description |
| --- | --- |
| `find pattern` | Filename search |
| `grep needle [glob]` | Content search |
| `dupes [min-size] [--delete]` | Duplicate files |
| `emptydirs [path] [--delete]` | Empty directories |
| `tree [path] [depth]` | Directory tree |
| `compare left right` | Compare two directories |
| `mirror src dst [--delete-extra]` | Directory mirror |

## Maintenance

| Command | Description |
| --- | --- |
| `cleanup [days] [pattern] [--delete]` | Prune old files |
| `rotate path [size-bytes]` | Log rotation |
| `replace needle new [glob] [--regex]` | Bulk find-and-replace |
| `sort [mode]` | Set list sort mode |

## Scripting

`--exec` runs a semicolon-separated command string without a TUI:

```sh
termfile --exec ":mkdir backup; :cp app.py backup/"
```

- `-f script.tf` reads commands from a file instead (one command per line).
- A failing command stops the script and the process exits with code 2.
- Exit codes: 0 success, 2 failure, 130 interrupt — safe inside cron jobs.

## Aliases

Aliases are defined in the config file:

```ini
[aliases]
d = ls
q = rm
```

The leading token of any command line is expanded before parsing.
