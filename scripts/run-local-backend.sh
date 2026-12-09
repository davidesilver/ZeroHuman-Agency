#!/bin/bash
set -euo pipefail

repo_root="$(cd "$(dirname "$0")/.." && pwd)"
export PATH="/opt/homebrew/opt/node/bin:/Users/claw/.npm-global/bin:/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin"
cd "$repo_root/python"
exec "$repo_root/python/.venv/bin/python" -m uvicorn src.content_engine.main:app --host 127.0.0.1 --port 8082
