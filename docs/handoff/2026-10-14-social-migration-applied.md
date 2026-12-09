---
type: handoff
date: 2026-10-14
status: publishing-migration-applied
seq: 3
prev: /Users/claw/Progetti/ZeroHuman-Agency/docs/handoff/2026-10-13-social-db-verification.md
---

## Obiettivo

Complete the authorized publishing-status migration and verify remote schema, migration history, and local DB readiness. This continues the preceding handoffs in the same chat.

## A che punto siamo

Applied `20261012164056_draft_publishing_status.sql` to `wbjmgczwqmdkitylfvud` using the installed Supabase CLI. Verified the generated remote `draft_status` enum includes `publishing` and migration history records version `20261012164056`. Version `043` remains unapplied.

The application's configured Supabase host matches the linked project. `POSTIZ_MODE=disabled`. No OAuth setup, account connection, publication, paid generation, Git commit, or Git push.

On October 14, the backend was running as PID 1256 but both `/health` and `/health/db` timed out. Restarted only `com.zerohuman.backend` with `launchctl kickstart -k`; new PID 96351. Afterwards `/health` returned HTTP 200 in 23 ms and `/health/db` returned HTTP 200, `status=ok`, `db=connected`, query latency 586 ms.

## Provato e NON ha funzionato

- The initial root-directory deployment dry-run failed on nine remote-only migrations and exposed pending unrelated version `043`; see the preceding handoff.
- The Supabase connector denied the read-only enum query. CLI `gen types --project-id ... --schema public` successfully verified enum labels before and after the migration instead.
- Local HTTP probes timed out before the backend restart, including the probe without a DB query. No claim that restarting fixes the underlying cause permanently.
- Native process sampling captured Python evaluation/attribute lookup activity but did not identify the responsible Python source frame. Root cause remains undetermined.

## Problemi incontrati e come risolti

Fetched all 41 remote migration-history files with `supabase migration fetch --linked --workdir <temporary-directory>`. The temporary directory copied only the existing CLI link metadata and contained no Git checkout. Added a byte-identical copy of the authorized migration, excluding `043`. A fresh dry-run showed exactly one file; pushed it with standard CLI history tracking. No history repair or remote rollback.

Recovered the nine absent migration files into the repo using exclusive file creation. Existing local migration files were not overwritten; many differ bytewise from the fetched versions, and a semantic comparison was outside this task.

## Decisioni prese

Apply only the already-authorized publishing migration. Preserve `043`, all preexisting edits, and disabled publication. Restore the local backend operationally without speculative code changes. Reviewed the single ALTER TYPE statement and exact deployment plan manually; no pre-commit gate was needed because no commit was made.

## File toccati

- This new handoff.
- Recovered from remote history into `supabase/migrations/`: `030_audit_indexes_and_search_path.sql`, `031_feature_flags.sql`, `032_brand_integrations.sql`, `037_deep_research_retriever_type.sql`, `038_video_tables.sql`, `039_carousel_to_reel_template.sql`, `040_heygen_quota.sql`, `041_brevo_campaigns.sql`, `042_email_automations.sql`.
- No application source or private env-file edits. Existing working-tree changes remain those listed in preceding handoffs and `git status --short`. HEAD `06b5c63`; recent commits `d0e3b8f`, `3d06709`, `d3d9599`, `0aeb0a1`.

## Dove vogliamo andare

1. Obtain the chosen LinkedIn/Instagram profiles and specific OAuth/account authorization before starting Postiz onboarding. Until then keep publication disabled.
2. Once onboarding is authorized and configured, execute the synthetic approved-draft end-to-end verification described in the October 12 handoff, using exact remote IDs and distinguishing QUEUE from PUBLISHED.
3. Handle `043_automated_shorts` separately. It has an older version than the now-applied timestamp migration; inspect the next dry-run and CLI options before its eventual deployment. Do not repair history to bypass it.
4. If backend health hangs again, capture Python-level frames and a reproduction before changing code. A restart restored responsiveness this time but does not establish the cause.

## Da sapere prima di toccare qualcosa

Runtime versions: Python 3.14.2, FastAPI 0.135.3, Starlette 1.0.0, AnyIO 4.13.0, Uvicorn 0.44.0, Pydantic 2.12.5, supabase-py 2.28.3. The readiness endpoint verifies a `brands` query, not the enum migration; both checks were performed separately.

Use `python/.venv/bin/python -m pytest`, not the pytest launcher with its obsolete shebang. Preserve the existing Git/CI restrictions from the October 12 handoff.

CLI used: `supabase` for migration fetch/list/dry-run/push and remote types, `launchctl` for the backend restart, `curl` for health probes, and native `sample` for a diagnostic process snapshot. No secrets printed.

## Skill suggerite

`ponytail`, `supabase:supabase`, `handoff`; Postiz onboarding only after the missing account choices and authorization are supplied.
