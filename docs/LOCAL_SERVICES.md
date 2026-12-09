# Local macOS services

`scripts/local-services.sh install` installs per-user LaunchAgents for the
native FastAPI backend, Next.js approval interface, and Postiz startup. The
backend runs as the logged-in macOS user so Codex subscription authentication
stays in that user's local environment. It binds to loopback on ports 8082 and
3000. Postiz binds to loopback on port 4007 and uses Docker's existing
`unless-stopped` container policy.

The Postiz LaunchAgent opens Docker Desktop at login, waits up to ten minutes
for its daemon, then starts the existing Postiz Compose stack. Backend and
frontend processes restart after exit with launchd throttling (30 seconds).
Logs are written under `~/Library/Logs/ZeroHuman/`.

```sh
scripts/local-services.sh install
scripts/local-services.sh status
scripts/local-services.sh stop
scripts/local-services.sh start
scripts/local-services.sh uninstall
```

`status` checks process registration plus the backend liveness and Supabase
readiness endpoints, the frontend login route, Postiz API response, and Docker
daemon. HTTP 401 from Postiz's unauthenticated current-user endpoint confirms
that its API answered; it does not mean an account or social profile is
configured. A running LaunchAgent means start-at-login and crash restart while
the user session is active. It does not provide uptime while the Mac is asleep,
powered off, or logged out.

The launcher does not approve, create, schedule, or publish posts. Postiz
account setup, API key creation, social OAuth connections, and outbound posts
remain explicit owner actions. Keep publication disabled until the publisher's
ambiguous-timeout and remote-publication reconciliation paths are verified.
Before enabling it against an existing database, apply
`supabase/migrations/20261012164056_draft_publishing_status.sql` with the
project's database deployment workflow. The local service installer never
changes the remote schema.
