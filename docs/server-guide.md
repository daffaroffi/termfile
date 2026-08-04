# Server guide

`termfile` is built for the daily file chores of a Linux server admin.
This guide walks through the most common jobs.

## Disk space triage

```sh
termfile --du /var                      # total usage
termfile --exec ":top 15 /var"          # largest subdirectories
termfile --exec ":report /var/log"      # extension breakdown
termfile --exec ":report /var/log --json"   # feed a dashboard
```

## Log housekeeping

```sh
# Rotate a growing log (numeric generations, like logrotate)
termfile --exec ":rotate /var/log/app.log 1000000"

# Prune files older than 30 days (dry run first)
termfile --exec ":cleanup 30 /var/log"
termfile --exec ":cleanup 30 /var/log --delete"

# Gzip old logs
termfile --exec ":gzip /var/log/app-2026-07.log"
```

## Backups and integrity

```sh
termfile --exec ":backup /srv/app /var/backups/app"
termfile --exec ":prune /var/backups/app 7"          # keep 7 newest
termfile --exec ":manifest /srv/app"                 # write checksums
termfile --exec ":verify /srv/app"                   # check them
```

See `examples/backup-and-verify.sh` for a full nightly script.

## Deploy hygiene

```sh
# Find leftover empty directories after rsync
termfile --exec ":emptydirs /srv/app --delete"

# Security scan before shipping
termfile --exec ":audit /srv/app"

# Bulk replace secrets or hosts across files
termfile --exec ":replace staging.internal prod.internal *.conf"
```

See `examples/deploy-checklist.sh` for a runnable checklist.

## Interactive SSH sessions

For slow links, the TUI stays snappy:

- `/` quick filter narrows large directories without re-listing.
- `m` marks multiple files for a single operation.
- `:` runs any palette command without leaving the TUI.
- `u` undoes the last file operation.

## Automation notes

- Script mode stops on the first failing command (exit 2).
- One-shot flags return exit 0 on success, 2 on failure, 130 on
  interrupt, which fits cron `MAILTO` usage.
- `--exec` commands print their status messages on stdout.
