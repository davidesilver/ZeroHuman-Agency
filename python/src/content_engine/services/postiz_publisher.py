"""Postiz Publisher — replaces the mock social_publisher.py

Dual-mode support:
  - self_hosted: calls local Docker Postiz instance
  - cloud:       calls Postiz SaaS / managed instance
  - disabled:    raises clear error (social publishing not available)

All platform OAuth is delegated to Postiz. Our app stores only opaque
integration_id references.
"""
from __future__ import annotations

import logging
from datetime import UTC, datetime, timedelta
from uuid import uuid4

from ..config import settings
from ..db import get_db
from ..utils.audit_trail import log_publish_event
from ..utils.url_safety import UnsafeURLError, assert_safe_public_url
from .postiz_client import PostizClient, PostizOutcomeUnknown

_logger = logging.getLogger("content_engine.postiz_publisher")

# Supported platform mappings (normalize aliases like "x" → "twitter")
_PLATFORM_ALIASES = {
    "x": "twitter",
    "twitter": "twitter",
}


def _normalize_platform(platform: str) -> str:
    return _PLATFORM_ALIASES.get(platform.lower(), platform.lower())


def _validate_media_urls(urls: list[str]) -> list[str]:
    """Filter media URLs to safe public https targets.

    Any URL that fails SSRF validation is logged and dropped — we do NOT
    raise, so a single bad asset doesn't block an otherwise-valid publish.
    """
    # Allow http only when Postiz runs in self-hosted mode and dev stack
    # might use plain http for public storage URLs (supabase local).
    allow_http = settings.postiz_mode == "self_hosted"
    safe: list[str] = []
    for u in urls:
        try:
            assert_safe_public_url(u, allow_http=allow_http)
            safe.append(u)
        except UnsafeURLError as e:
            _logger.warning("Dropping unsafe media URL %r: %s", u, e)
    return safe


def _is_postiz_enabled() -> bool:
    return settings.postiz_mode in ("self_hosted", "cloud")


async def _get_active_integrations(
    brand_id: str, platforms: list[str],
) -> list[dict]:
    """Resolve Postiz integration IDs for the given platforms.

    Returns list of dicts: [{"platform": "linkedin", "integration_id": "..."}, ...]
    Raises ValueError if any platform is missing an active integration.
    """
    db = get_db()
    normalized = [_normalize_platform(p) for p in platforms]

    rows = (
        db.table("brand_social_integrations")
        .select("platform, postiz_integration_id, postiz_channel_name")
        .eq("brand_id", brand_id)
        .eq("is_active", True)
        .in_("platform", normalized)
        .execute()
        .data
        or []
    )

    found = {r["platform"]: r for r in rows}
    missing = [p for p in normalized if p not in found]
    if missing:
        raise ValueError(
            f"No active Postiz integration for platforms: {', '.join(missing)}. "
            f"Connect them in Postiz UI, then paste integration IDs in Settings → Social Connections."
        )

    provider_records = await PostizClient().list_integrations()
    by_id = {
        str(item.get("id")): item
        for item in provider_records
        if isinstance(item, dict) and item.get("id") and not item.get("disabled")
    }
    supported = {
        "linkedin": {"linkedin", "linkedin-page"},
        "instagram": {"instagram", "instagram-standalone"},
        "twitter": {"twitter", "x"},
    }
    resolved = []
    for platform in normalized:
        row = found[platform]
        integration_id = str(row["postiz_integration_id"])
        remote = by_id.get(integration_id)
        provider = str(remote.get("identifier", "")) if remote else ""
        if not remote or provider not in supported.get(platform, set()):
            raise ValueError(
                f"Postiz integration for {platform} is missing, disabled, or has a different provider."
            )
        resolved.append({
            "platform": platform,
            "integration_id": integration_id,
            "provider": provider,
            "channel_name": row.get("postiz_channel_name"),
        })
    return resolved


def _postiz_settings(integrations: list[dict], media_count: int) -> dict[str, dict]:
    settings_by_provider = {}
    for integration in integrations:
        provider = integration["provider"]
        if provider in {"linkedin", "linkedin-page"}:
            settings_by_provider[provider] = {
                "__type": provider,
                "post_as_images_carousel": media_count > 1,
            }
        elif provider in {"instagram", "instagram-standalone"}:
            settings_by_provider[provider] = {"__type": provider, "post_type": "post"}
    return settings_by_provider


def _attempt_metadata(metadata: object) -> dict:
    return metadata if isinstance(metadata, dict) else {}


def _claim_publish_attempt(db, *, brand_id: str, draft: dict, integrations: list[dict]):
    metadata = draft.get("metadata")
    metadata = metadata if isinstance(metadata, dict) else {}
    previous = metadata.get("postiz_attempt") or {}
    if previous.get("state") in {"dispatching", "unknown", "accepted", "scheduled", "published"}:
        raise ValueError("This draft already has a Postiz attempt; reconcile it before resubmitting.")
    attempt_id = str(uuid4())
    metadata = {
        **metadata,
        "postiz_attempt": {
            "id": attempt_id,
            "state": "dispatching",
            "started_at": datetime.now(UTC).isoformat(),
            "integrations": [
                {"id": item["integration_id"], "platform": item["platform"]}
                for item in integrations
            ],
        },
    }
    claimed = (
        db.table("content_drafts")
        .update({"status": "publishing", "metadata": metadata})
        .eq("id", draft["id"])
        .eq("brand_id", brand_id)
        .eq("status", draft["status"])
        .select("id")
        .execute()
        .data
        or []
    )
    if not claimed:
        raise ValueError("Draft changed before the Postiz attempt could be reserved.")
    return attempt_id, metadata


def _postiz_receipt_ids(result: object, integrations: list[dict]) -> dict[str, str]:
    rows = result if isinstance(result, list) else []
    wanted = {item["integration_id"]: item["platform"] for item in integrations}
    receipts: dict[str, str] = {}
    for row in rows:
        if not isinstance(row, dict):
            continue
        integration_id = row.get("integration")
        if isinstance(integration_id, dict):
            integration_id = integration_id.get("id")
        post_id = row.get("postId") or row.get("id")
        if integration_id in wanted and post_id:
            receipts[wanted[integration_id]] = str(post_id)
    return receipts


def _save_attempt(db, *, brand_id: str, draft_id: str, metadata: dict, state: str,
                  postiz_post_ids: dict[str, str] | None = None, status: str = "publishing") -> None:
    attempt = dict(metadata["postiz_attempt"])
    attempt["state"] = state
    if postiz_post_ids is not None:
        attempt["postiz_post_ids"] = postiz_post_ids
    db.table("content_drafts").update({
        "status": status,
        "metadata": {**metadata, "postiz_attempt": attempt},
    }).eq("id", draft_id).eq("brand_id", brand_id).execute()


async def publish_now(
    brand_id: str,
    draft_id: str,
    platforms: list[str],
    *,
    media_urls: list[str] | None = None,
) -> dict:
    """Submit an approved draft to Postiz and record acceptance, not publication."""
    if not _is_postiz_enabled():
        raise RuntimeError(
            f"Social publishing is disabled (POSTIZ_MODE={settings.postiz_mode}). "
            "Set POSTIZ_MODE=self_hosted or cloud and configure POSTIZ_API_URL + POSTIZ_API_KEY."
        )

    db = get_db()
    draft = (
        db.table("content_drafts")
        .select("id, title, body, media_urls, status, metadata")
        .eq("id", draft_id)
        .eq("brand_id", brand_id)
        .single()
        .execute()
        .data
    )
    if not draft:
        raise ValueError(f"Draft {draft_id} not found")

    if draft.get("status") not in ("approved", "scheduled"):
        raise ValueError("Draft must be approved or scheduled before publishing")

    text = f"{draft.get('title', '')}\n\n{draft.get('body', '')}".strip()

    # Resolve integrations
    integrations = await _get_active_integrations(brand_id, platforms)

    # Attach generated media if available and caller didn't override
    post_media = media_urls or []
    if not post_media and draft.get("media_urls"):
        post_media = list(draft["media_urls"])
    post_media = _validate_media_urls(post_media)
    if any(item["platform"] == "instagram" for item in integrations) and not post_media:
        raise ValueError("Instagram feed posts require at least one approved media asset.")

    client = PostizClient()
    media = [await client.upload_from_url(url) for url in post_media]
    attempt_id, metadata = _claim_publish_attempt(
        db, brand_id=brand_id, draft=draft, integrations=integrations
    )
    try:
        result = await client.create_post(
            integrations=[
                {"id": item["integration_id"], "provider": item["provider"]}
                for item in integrations
            ],
            content=text,
            media=media,
            settings_by_platform=_postiz_settings(integrations, len(media)),
        )
    except PostizOutcomeUnknown:
        _save_attempt(
            db, brand_id=brand_id, draft_id=draft_id, metadata=metadata, state="unknown"
        )
        raise
    except Exception:
        _save_attempt(
            db, brand_id=brand_id, draft_id=draft_id, metadata=metadata,
            state="rejected", status=draft["status"],
        )
        raise

    postiz_post_ids = _postiz_receipt_ids(result, integrations)
    if set(postiz_post_ids) != {item["platform"] for item in integrations}:
        _save_attempt(db, brand_id=brand_id, draft_id=draft_id, metadata=metadata, state="unknown")
        raise PostizOutcomeUnknown("Postiz returned an incomplete receipt; reconcile before retrying")
    _save_attempt(
        db, brand_id=brand_id, draft_id=draft_id, metadata=metadata,
        state="accepted", postiz_post_ids=postiz_post_ids,
    )

    await log_publish_event(
        brand_id, draft_id,
        action="postiz_publish",
        platform=",".join(platforms),
        status="accepted",
        details={"postiz_post_ids": postiz_post_ids, "attempt_id": attempt_id},
    )

    return {
        "draft_id": draft_id,
        "platforms": platforms,
        "postiz_post_ids": postiz_post_ids,
        "status": "accepted",
        "publication_confirmed": False,
        "attempt_id": attempt_id,
    }


async def schedule_post(
    brand_id: str,
    draft_id: str,
    scheduled_at: str,
    platforms: list[str] | None = None,
) -> dict:
    """Schedule a draft for future publishing via Postiz.

    If platforms are provided, the post is scheduled on Postiz immediately.
    If not, the draft is only marked scheduled locally and will be sent to
    Postiz by the daily scheduler when the time arrives.
    """
    if platforms and not _is_postiz_enabled():
        raise RuntimeError("Postiz is disabled; platform scheduling was not submitted.")

    db = get_db()
    draft = (
        db.table("content_drafts")
        .select("id, title, body, media_urls, status, metadata")
        .eq("id", draft_id)
        .eq("brand_id", brand_id)
        .single()
        .execute()
        .data
    )
    if not draft:
        raise ValueError(f"Draft {draft_id} not found")
    if draft.get("status") not in ("approved", "scheduled"):
        raise ValueError("Draft must be approved before scheduling")

    text = f"{draft.get('title', '')}\n\n{draft.get('body', '')}".strip()

    postiz_post_ids: dict[str, str] = {}

    # If platforms provided and Postiz enabled, schedule on Postiz now
    if platforms and _is_postiz_enabled():
        integrations = await _get_active_integrations(brand_id, platforms)
        post_media = _validate_media_urls(list(draft.get("media_urls") or []))
        client = PostizClient()
        media = [await client.upload_from_url(url) for url in post_media]
        if any(item["platform"] == "instagram" for item in integrations) and not media:
            raise ValueError("Instagram feed posts require at least one approved media asset.")
        attempt_id, current_meta = _claim_publish_attempt(
            db, brand_id=brand_id, draft=draft, integrations=integrations
        )
        try:
            result = await client.create_post(
                integrations=[
                    {"id": item["integration_id"], "provider": item["provider"]}
                    for item in integrations
                ],
                content=text,
                scheduled_at=scheduled_at,
                media=media,
                settings_by_platform=_postiz_settings(integrations, len(media)),
            )
        except PostizOutcomeUnknown:
            _save_attempt(
                db, brand_id=brand_id, draft_id=draft_id, metadata=current_meta,
                state="unknown",
            )
            raise
        except Exception:
            _save_attempt(
                db, brand_id=brand_id, draft_id=draft_id, metadata=current_meta,
                state="rejected", status=draft["status"],
            )
            raise
        postiz_post_ids = _postiz_receipt_ids(result, integrations)
        if set(postiz_post_ids) != {item["platform"] for item in integrations}:
            _save_attempt(
                db, brand_id=brand_id, draft_id=draft_id, metadata=current_meta,
                state="unknown",
            )
            raise PostizOutcomeUnknown(
                "Postiz returned an incomplete receipt; reconcile before retrying"
            )
        attempt = dict(current_meta["postiz_attempt"])
        attempt.update({"state": "scheduled", "postiz_post_ids": postiz_post_ids})
        current_meta = {**current_meta, "postiz_attempt": attempt}
        current_meta["scheduled_platforms"] = platforms
    else:
        current_meta = _attempt_metadata(draft.get("metadata"))
        current_meta["scheduled_platforms"] = platforms or []

    # Update draft
    current_meta = {
        **_attempt_metadata(current_meta),
        "postiz_post_ids": postiz_post_ids,
        "scheduled_platforms": platforms or [],
    }

    db.table("content_drafts").update({
        "status": "scheduled",
        "scheduled_at": scheduled_at,
        "metadata": current_meta,
    }).eq("id", draft_id).eq("brand_id", brand_id).execute()

    # Calendar event — schema uses scheduled_date/scheduled_time (not scheduled_at).
    # event_status enum: 'planned' | 'confirmed' | 'published'  (no 'scheduled').
    # event_type enum: 'newsletter' | 'social' | 'blog_video' | 'sponsorship'.
    from datetime import datetime as _dt
    try:
        _parsed = _dt.fromisoformat(scheduled_at.replace("Z", "+00:00"))
        _sched_date = _parsed.date().isoformat()
        _sched_time = _parsed.time().isoformat()
    except (ValueError, AttributeError):
        _sched_date = scheduled_at[:10]  # fallback: first 10 chars
        _sched_time = None

    db.table("calendar_events").insert({
        "brand_id": brand_id,
        "title": draft.get("title", "Scheduled Post"),
        "event_type": "social",
        "scheduled_date": _sched_date,
        "scheduled_time": _sched_time,
        "draft_id": draft_id,
        "status": "planned",
    }).execute()

    await log_publish_event(
        brand_id, draft_id,
        action="schedule_post",
        platform=",".join(platforms or []),
        status="scheduled",
        details={"scheduled_at": scheduled_at, "postiz_post_ids": postiz_post_ids,
                 "attempt_id": attempt_id if platforms else None},
    )

    return {
        "draft_id": draft_id,
        "status": "scheduled",
        "scheduled_at": scheduled_at,
        "postiz_post_ids": postiz_post_ids,
    }


async def reconcile_publication(
    brand_id: str,
    draft_id: str,
    postiz_post_ids: dict[str, str],
) -> dict:
    """Confirm Postiz state only from exact remote post and integration IDs."""
    db = get_db()
    draft = (
        db.table("content_drafts")
        .select("id, status, metadata")
        .eq("id", draft_id)
        .eq("brand_id", brand_id)
        .single()
        .execute()
        .data
    )
    if not draft:
        raise ValueError("Draft not found.")
    metadata = _attempt_metadata(draft.get("metadata"))
    attempt = metadata.get("postiz_attempt") or {}
    unresolved = (
        draft.get("status") == "publishing"
        and attempt.get("state") in {"unknown", "accepted", "dispatching"}
    )
    already_scheduled = (
        draft.get("status") == "scheduled"
        and attempt.get("state") == "scheduled"
    )
    if not (unresolved or already_scheduled):
        raise ValueError("Draft has no Postiz attempt that can be reconciled.")
    expected = attempt.get("integrations") or []
    if not expected or set(postiz_post_ids) != {item["platform"] for item in expected}:
        raise ValueError("Provide the Postiz post ID for every attempted platform.")

    started = datetime.fromisoformat(attempt["started_at"].replace("Z", "+00:00"))
    posts = await PostizClient().list_posts(
        start_date=(started - timedelta(minutes=10)).isoformat(),
        end_date=(datetime.now(UTC) + timedelta(minutes=1)).isoformat(),
    )
    by_id = {str(post.get("id")): post for post in posts if isinstance(post, dict) and post.get("id")}
    matches = []
    for item in expected:
        post_id = postiz_post_ids[item["platform"]]
        remote = by_id.get(str(post_id))
        if not remote:
            return {"draft_id": draft_id, "status": "unresolved", "publication_confirmed": False}
        remote_integration = remote.get("integration")
        if isinstance(remote_integration, dict):
            remote_integration = remote_integration.get("id")
        if str(remote_integration) != str(item["id"]):
            raise ValueError("A Postiz post ID belongs to a different integration.")
        matches.append(remote)

    states = {str(post.get("state", "")).upper() for post in matches}
    if states == {"PUBLISHED"} and all(post.get("releaseURL") for post in matches):
        final_status = "published"
        attempt_state = "published"
        published_url = next(post["releaseURL"] for post in matches if post.get("releaseURL"))
    elif states == {"QUEUE"}:
        final_status = "scheduled"
        attempt_state = "scheduled"
        published_url = None
    else:
        return {"draft_id": draft_id, "status": "unresolved", "publication_confirmed": False}

    attempt = {
        **attempt,
        "state": attempt_state,
        "postiz_post_ids": postiz_post_ids,
        "reconciled_at": datetime.now(UTC).isoformat(),
    }
    update = {
        "status": final_status,
        "metadata": {**metadata, "postiz_attempt": attempt},
    }
    if published_url:
        update["published_at"] = datetime.now(UTC).isoformat()
        update["published_url"] = published_url
    db.table("content_drafts").update(update).eq("id", draft_id).eq("brand_id", brand_id).execute()
    return {
        "draft_id": draft_id,
        "status": final_status,
        "publication_confirmed": final_status == "published",
        "postiz_post_ids": postiz_post_ids,
        "published_url": published_url,
    }


async def publish_scheduled_via_postiz(brand_id: str, draft: dict) -> dict:
    """Called by scheduler to publish a draft that has reached its scheduled time.

    If the draft was already scheduled on Postiz (has postiz_post_ids), this is
    a no-op because Postiz handles the actual publish. Otherwise, we publish now.
    """
    if not _is_postiz_enabled():
        raise RuntimeError("Postiz not enabled — cannot publish scheduled posts")

    metadata = _attempt_metadata(draft.get("metadata"))
    attempt = metadata.get("postiz_attempt") or {}
    if attempt.get("state") in {"dispatching", "unknown", "accepted"}:
        raise RuntimeError("Postiz outcome is unresolved; reconcile it before retrying.")
    existing_postiz_ids = attempt.get("postiz_post_ids") or metadata.get("postiz_post_ids", {})

    # If already scheduled on Postiz, it's Postiz's job to publish at the right time
    if existing_postiz_ids:
        result = await reconcile_publication(brand_id, draft["id"], existing_postiz_ids)
        if result.get("status") == "scheduled":
            result["status"] = "scheduled_on_platform"
        return result

    # Otherwise publish now
    scheduled_platforms = metadata.get("scheduled_platforms", [])
    if not scheduled_platforms:
        # Fallback: use draft.platform as single target
        scheduled_platforms = [draft.get("platform", "linkedin")]

    return await publish_now(
        brand_id=brand_id,
        draft_id=draft["id"],
        platforms=scheduled_platforms,
    )
