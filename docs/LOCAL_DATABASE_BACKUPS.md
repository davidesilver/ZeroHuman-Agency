# Local database backups

Backups of Postiz and Temporal are written to:

`~/Library/CloudStorage/OneDrive-Personale/Backups/ZeroHuman/<UTC timestamp>/`

Supabase is online and is not included in this local backup job.

## Contents and verification

Each snapshot contains separate folders for `postiz-postgres` and `temporal-postgresql`. Each folder includes custom-format PostgreSQL dumps, `databases.json` mapping dump numbers to database names, and `roles.sql` without role passwords. `sha256.json` records checksums.

The script captures all connectable, non-template databases, including `postgres`. The current application databases are `postiz-db-local` and `temporal`. Temporal is Postiz's job orchestration service, not a temporary database.

Snapshots are staged in `~/Library/Caches/ZeroHuman/db-backup/`, then copied, checksum-verified, and renamed from `.partial` to their final timestamp. A failed run does not produce a completed snapshot. Ignore `.partial` directories. Concurrent runs are prevented with a file lock. The latest 7 snapshots are kept (a corrupted dump must not overwrite the only good copy); older ones and stale `.partial` folders are deleted after a successful run.

OneDrive handles cloud synchronization; a successful local copy does not independently confirm cloud upload. Keep the OneDrive app running and inspect its sync status when checking off-device recovery.

## Schedule and commands

LaunchAgent: `~/Library/LaunchAgents/com.zerohuman.db-backup.plist`.
Runs daily at **09:00 local time**, and when the agent is loaded at login. Calendar jobs missed during sleep run after wake; this requires a logged-in macOS session and running Docker/database containers. It does not start Docker by itself.

Logs: `~/Library/Logs/ZeroHuman/db-backup.log`.

Run manually:

```sh
PATH=/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin /usr/bin/python3 scripts/backup-local-databases.py
```

Run a backup with a full restore test:

```sh
PATH=/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin /usr/bin/python3 scripts/backup-local-databases.py --verify-restore
```

The restore test creates a unique scratch database for each dump, restores with `--exit-on-error --no-owner --no-acl`, and drops the scratch database afterwards. It does not replace active databases. The first snapshot on October 14, 2026 passed this test for all four databases. This checks schema/data restoration; production roles and credentials require their own recovery procedure. Private env files and Docker volumes/uploads are not included.

Check automatic execution:

```sh
launchctl print gui/$(id -u)/com.zerohuman.db-backup
tail -20 ~/Library/Logs/ZeroHuman/db-backup.log
```

For recovery, consult `databases.json` before choosing a dump. Restore into a newly created database using `pg_restore` from the matching PostgreSQL major version (Postiz 17; Temporal 16), then verify it before switching the application. Role passwords are intentionally absent from the globals file.
