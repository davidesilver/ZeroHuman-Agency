#!/usr/bin/python3
"""Back up the local Postiz/Temporal PostgreSQL databases to OneDrive."""

import argparse
import datetime
import fcntl
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import uuid


def docker(container, command, *args, **kwargs):
    return subprocess.run(
        ["docker", "exec", "-i", container, "sh", "-c", command, "backup", *args],
        check=True, timeout=300, **kwargs
    )


def checksum(path):
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def backup(verify_restore=False):
    os.umask(0o077)
    state = Path.home() / "Library/Caches/ZeroHuman/db-backup"
    state.mkdir(parents=True, exist_ok=True)
    destination = Path.home() / "Library/CloudStorage/OneDrive-Personale/Backups/ZeroHuman"
    with (state / "lock").open("w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        with tempfile.TemporaryDirectory(dir=state) as staging:
            staging = Path(staging)
            for container in ("postiz-postgres", "temporal-postgresql"):
                folder = staging / container
                folder.mkdir()
                with (folder / "roles.sql").open("wb") as output:
                    docker(container, 'exec pg_dumpall -U "$POSTGRES_USER" --globals-only --no-role-passwords', stdout=output)
                databases = docker(
                    container,
                    'exec psql -U "$POSTGRES_USER" -d postgres -Atc "$1"',
                    "SELECT datname FROM pg_database WHERE NOT datistemplate AND datallowconn ORDER BY datname",
                    capture_output=True, text=True,
                ).stdout.splitlines()
                for index, database in enumerate(databases):
                    archive = folder / (str(index) + ".dump")
                    with archive.open("wb") as output:
                        docker(container, 'exec pg_dump -U "$POSTGRES_USER" -Fc -d "$1"', database, stdout=output)
                    with archive.open("rb") as source:
                        docker(container, "exec pg_restore --list", stdin=source, stdout=subprocess.DEVNULL)
                    if verify_restore:
                        scratch = "backup_verify_" + uuid.uuid4().hex
                        docker(container, 'exec createdb -U "$POSTGRES_USER" "$1"', scratch)
                        try:
                            with archive.open("rb") as source:
                                docker(container, 'exec pg_restore -U "$POSTGRES_USER" --exit-on-error --no-owner --no-acl -d "$1"', scratch, stdin=source)
                        finally:
                            docker(container, 'exec dropdb -U "$POSTGRES_USER" "$1"', scratch)
                    print("Verified:", container, database, "restore" if verify_restore else "archive", flush=True)
                (folder / "databases.json").write_text(json.dumps(databases, indent=2) + "\n")
            manifest = {
                str(path.relative_to(staging)): checksum(path)
                for path in staging.rglob("*") if path.is_file()
            }
            (staging / "sha256.json").write_text(json.dumps(manifest, indent=2) + "\n")
            destination.mkdir(parents=True, exist_ok=True)
            stamp = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H%M%S.%fZ")
            pending = destination / ("." + stamp + ".partial")
            shutil.copytree(staging, pending)
            for name, digest in manifest.items():
                if checksum(pending / name) != digest:
                    raise RuntimeError("Copied backup checksum mismatch: " + name)
            completed = destination / stamp
            pending.rename(completed)
            done = sorted(d for d in destination.iterdir() if not d.name.startswith("."))
            for old in [d for d in destination.iterdir() if d.name.startswith(".")] + done[:-7]:  # ultimi 7 snapshot (protegge anche da un dump corrotto)
                shutil.rmtree(old, ignore_errors=True)
            print("Backup completed:", completed, flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verify-restore", action="store_true", help="Restore each dump into a disposable database and remove it afterwards.")
    backup(parser.parse_args().verify_restore)
