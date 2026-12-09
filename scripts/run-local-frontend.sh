#!/bin/bash
set -euo pipefail

repo_root="$(cd "$(dirname "$0")/.." && pwd)"
export PATH="/opt/homebrew/opt/node/bin:/Users/claw/.npm-global/bin:/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin"
cd "$repo_root"
exec npm run start -- --hostname 127.0.0.1 --port 3000
