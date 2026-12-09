---
type: handoff
date: 2026-10-13
status: blocked-by-migration-divergence
seq: 2
prev: /Users/claw/Progetti/ZeroHuman-Agency/docs/handoff/2026-10-13-social-skills.md
---

## Obiettivo

Apply the authorized draft publishing migration after verifying its full remote impact, then check DB readiness. Resume the preceding handoff without assuming its observations remain current.

## A che punto siamo

Read both preceding handoffs and the full project rules. Supabase CLI 2.75.0 is installed and authenticated. Linked project `wbjmgczwqmdkitylfvud` matches the host in the application's `.env.local`. `POSTIZ_MODE=disabled`.

`supabase migration list --linked` succeeded. All 34 local SQL migration files were inventoried. Remote-only versions: `030`, `031`, `032`, `037`, `038`, `039`, `040`, `041`, `042`. Local-only versions: `043`, `20261012164056`. All other local versions have matching remote history entries; this does not prove SQL contents match.

`GET http://127.0.0.1:8082/health/db` returned HTTP 200 with `status=ok`, `db=connected`, latency 1429 ms. Source at `python/src/content_engine/main.py:138` only queries `brands`; this verifies connectivity, not the enum change.

## Provato e NON ha funzionato

- `supabase db push --linked --dry-run` refused because remote migration versions are missing locally. No actual push attempted.
- A read-only enum query through the Supabase connector returned permission denied. Current enum labels remain unverified.
- No `/pocock` command or skill with that exact name found in the inspected user command/skill locations. A Matt Pocock plugin exists, but its setup skill is not assumed to be the intended command.

## Problemi incontrati e come risolti

The CLI suggests repairing history as reverted, but that would misrepresent applied remote migrations. No repair, pull, or remote write performed. Official CLI docs and changelog were consulted; use installed-command help because current docs include newer CLI features.

## Decisioni prese

Do not push: `043_automated_shorts.sql` is also pending and outside the publishing migration authorization. It changes video schema/constraints and inserts a template. The authorized migration only adds `publishing` to `public.draft_status`.

Keep OAuth, publication, and unrelated Postiz P2 untouched. No code changes, tests, Git commits, or Git pushes in this continuation.

## File toccati

Only this new handoff. Existing dirty working tree preserved; see `git status --short` and the previous handoff for the affected files. HEAD remains `06b5c63`; recent commits: `d0e3b8f`, `3d06709`, `d3d9599`, `0aeb0a1`.

## Dove vogliamo andare

1. Recover the nine missing migration files from a trusted source or remote migration history without changing the remote history. Discover `supabase migration fetch --help` before using it; avoid overwriting existing files.
2. Resolve the scope of pending `043` explicitly, or establish a supported deployment path applying only the authorized publishing migration with correct history tracking. Do not silently include `043`.
3. Recheck project identity, working tree, migration list, and dry-run immediately before any authorized write. Apply the publishing migration only once the exact remote impact is clear.
4. Verify enum labels and migration history after application, then repeat `/health/db`. Keep `POSTIZ_MODE=disabled`.

## Da sapere prima di toccare qualcosa

No secrets printed. Do not run the suggested `migration repair --status reverted` to bypass divergence. Preserve all preexisting uncommitted changes and the commit/CI restrictions in the October 12 handoff.

CLI used: installed `supabase` for help, version, migration inventory, and read-only deployment dry-run.

## Skill suggerite

`supabase:supabase`, `ponytail`, `handoff`.
