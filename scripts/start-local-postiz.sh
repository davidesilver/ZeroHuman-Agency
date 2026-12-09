#!/bin/bash
set -euo pipefail

postiz_root="/Users/claw/Progetti/Postiz"
export PATH="/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin"

open -a Docker
for _ in $(seq 1 300); do
  if docker info >/dev/null 2>&1; then
    exec "$postiz_root/postiz-local.sh" up -d
  fi
  sleep 2
done

printf '%s\n' "Docker daemon did not become ready within 10 minutes." >&2
exit 1
