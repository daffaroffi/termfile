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

## Cron jobs

```cron
# Nightly: rotate a growing log, then prune old logs (dry run first!)
0 2 * * * termfile --exec ":rotate /var/log/app.log 1000000; :cleanup 30 /var/log --delete" >> /var/log/termfile.log 2>&1

# Weekly: verify the backup manifest, mail on failure
0 3 * * 0 termfile --exec ":verify /srv/app" || mail -s "verify failed" ops@example.com
```

`--exec` runs without a TTY: every command prints plain status lines on
stdout and the exit code tells cron how it went, so `MAILTO` or a monitoring
hook only fires on failure.

## Automation notes

- Script mode stops on the first failing command (exit 2).
- One-shot flags return exit 0 on success, 2 on failure, 130 on
  interrupt, which fits cron `MAILTO` usage.
- `--exec` commands print their status messages on stdout.
