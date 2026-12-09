#!/bin/bash
set -euo pipefail

repo_root="$(cd "$(dirname "$0")/.." && pwd)"
launch_agents="$HOME/Library/LaunchAgents"
log_dir="$HOME/Library/Logs/ZeroHuman"
uid="$(id -u)"
domain="gui/$uid"
labels=(com.zerohuman.backend com.zerohuman.frontend com.zerohuman.postiz)

write_agent() {
  local label="$1" program="$2" keep_alive="$3" throttle="$4"
  local path="$launch_agents/$label.plist"
  cat > "$path" <<PLIST
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>Label</key><string>$label</string>
  <key>ProgramArguments</key><array><string>$program</string></array>
  <key>RunAtLoad</key><true/>
  <key>KeepAlive</key><$keep_alive/>
  <key>ThrottleInterval</key><integer>$throttle</integer>
  <key>ExitTimeOut</key><integer>20</integer>
  <key>WorkingDirectory</key><string>$repo_root</string>
  <key>StandardOutPath</key><string>$log_dir/$label.log</string>
  <key>StandardErrorPath</key><string>$log_dir/$label.log</string>
  <key>Umask</key><integer>63</integer>
</dict>
</plist>
PLIST
  chmod 600 "$path"
  plutil -lint "$path" >/dev/null
}

load_agents() {
  for label in "${labels[@]}"; do
    launchctl bootout "$domain/$label" >/dev/null 2>&1 || true
  done
  for label in "${labels[@]}"; do
    launchctl bootstrap "$domain" "$launch_agents/$label.plist"
  done
}

case "${1:-status}" in
  install)
    mkdir -p "$launch_agents" "$log_dir"
    chmod 700 "$log_dir"
    write_agent com.zerohuman.backend "$repo_root/scripts/run-local-backend.sh" true 30
    write_agent com.zerohuman.frontend "$repo_root/scripts/run-local-frontend.sh" true 30
    write_agent com.zerohuman.postiz "$repo_root/scripts/start-local-postiz.sh" false 60
    load_agents
    ;;
  start)
    load_agents
    ;;
  stop)
    for label in "${labels[@]}"; do
      launchctl bootout "$domain/$label" >/dev/null 2>&1 || true
    done
    if docker info >/dev/null 2>&1; then
      /Users/claw/Progetti/Postiz/postiz-local.sh down
    fi
    ;;
  uninstall)
    "$0" stop
    for label in "${labels[@]}"; do
      rm -f "$launch_agents/$label.plist"
    done
    ;;
  status|health)
    healthy=1
    for label in "${labels[@]}"; do
      if launchctl print "$domain/$label" >/dev/null 2>&1; then
        printf '%s: loaded\n' "$label"
      else
        printf '%s: not loaded\n' "$label"
        healthy=0
      fi
    done
    for probe in \
      'backend http://127.0.0.1:8082/health' \
      'database http://127.0.0.1:8082/health/db' \
      'frontend http://127.0.0.1:3000/login' \
      'postiz http://127.0.0.1:4007/api/public/v1/me'; do
      name="${probe%% *}"
      url="${probe#* }"
      code="$(curl --silent --show-error --max-time 8 -o /dev/null -w '%{http_code}' "$url" 2>/dev/null || true)"
      case "$name:$code" in
        backend:200|database:200|frontend:200|postiz:401|postiz:200)
          printf '%s: healthy (HTTP %s)\n' "$name" "$code" ;;
        *)
          printf '%s: unhealthy (HTTP %s)\n' "$name" "${code:-no response}"
          healthy=0
      esac
    done
    if docker info >/dev/null 2>&1; then
      printf '%s\n' 'docker: ready'
    else
      printf '%s\n' 'docker: unavailable'
      healthy=0
    fi
    [ "$healthy" -eq 1 ]
    ;;
  *)
    printf 'Usage: %s {install|start|stop|status|health|uninstall}\n' "$0" >&2
    exit 2
    ;;
esac
