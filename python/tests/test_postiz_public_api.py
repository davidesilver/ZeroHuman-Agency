import json

import httpx
import pytest

from content_engine.config.settings import Settings
from content_engine.services import postiz_client, postiz_publisher
from content_engine.services.postiz_client import PostizClient, PostizOutcomeUnknown


@pytest.mark.asyncio
async def test_create_post_uses_documented_payload_and_bare_api_key(monkeypatch):
    seen = {}

    async def handler(request):
        seen["request"] = request
        seen["body"] = json.loads(request.content)
        return httpx.Response(
            200,
            json=[
                {"postId": "post-li", "integration": "integration-li"},
                {"postId": "post-ig", "integration": "integration-ig"},
            ],
        )

    client = httpx.AsyncClient(transport=httpx.MockTransport(handler))

    async def get_client():
        return client

    monkeypatch.setattr(postiz_client, "get_shared_client", get_client)
    result = await PostizClient("http://postiz.local", "test-api-key").create_post(
        integrations=[
            {"id": "integration-li", "provider": "linkedin-page"},
            {"id": "integration-ig", "provider": "instagram-standalone"},
        ],
        content="Synthetic post for contract verification",
        media=[{"id": "media-1", "path": "https://media.example/image.jpg"}],
        settings_by_platform={
            "linkedin-page": {"__type": "linkedin-page", "post_as_images_carousel": False},
            "instagram-standalone": {"__type": "instagram-standalone", "post_type": "post"},
        },
    )
    await client.aclose()

    assert result[0]["postId"] == "post-li"
    assert seen["request"].headers["Authorization"] == "test-api-key"
    assert "Bearer " not in seen["request"].headers["Authorization"]
    assert "Idempotency-Key" not in seen["request"].headers
    assert seen["request"].url.path == "/public/v1/posts"
    body = seen["body"]
    assert body["type"] == "now"
    assert len(body["posts"]) == 2
    assert body["posts"][0]["integration"] == {"id": "integration-li"}
    assert body["posts"][0]["value"][0]["image"][0]["id"] == "media-1"
    assert body["posts"][1]["settings"]["__type"] == "instagram-standalone"


@pytest.mark.asyncio
async def test_create_post_does_not_retry_server_error(monkeypatch):
    calls = 0

    async def handler(_request):
        nonlocal calls
        calls += 1
        return httpx.Response(503, json={"error": "temporary"})

    client = httpx.AsyncClient(transport=httpx.MockTransport(handler))

    async def get_client():
        return client

    monkeypatch.setattr(postiz_client, "get_shared_client", get_client)
    with pytest.raises(PostizOutcomeUnknown):
        await PostizClient("http://postiz.local", "test-api-key").create_post(
            integrations=[{"id": "integration-li", "provider": "linkedin"}],
            content="Synthetic post",
        )
    await client.aclose()

    assert calls == 1


def test_settings_read_postiz_mode_and_api_url(monkeypatch):
    monkeypatch.setenv("POSTIZ_MODE", "self_hosted")
    monkeypatch.setenv("POSTIZ_API_URL", "http://127.0.0.1:4007")
    monkeypatch.setenv("POSTIZ_API_KEY", "local-test-key")

    settings = Settings(_env_file=None)

    assert settings.postiz_mode == "self_hosted"
    assert settings.postiz_api_url == "http://127.0.0.1:4007"
    assert settings.postiz_api_key == "local-test-key"


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("remote_state", "expected_status", "confirmed"),
    [("QUEUE", "scheduled", False), ("PUBLISHED", "published", True)],
)
async def test_reconcile_requires_exact_post_and_integration(
    monkeypatch, remote_state, expected_status, confirmed
):
    draft = {
        "id": "draft-1",
        "status": "scheduled",
        "metadata": {
            "postiz_attempt": {
                "state": "scheduled",
                "started_at": "2026-10-12T10:00:00+00:00",
                "integrations": [{"id": "integration-li", "platform": "linkedin"}],
            }
        },
    }
    updates = []

    class Query:
        def __init__(self, table):
            self.table = table

        def select(self, *_args):
            return self

        def update(self, values):
            updates.append((self.table, values))
            return self

        def eq(self, *_args):
            return self

        def single(self):
            return self

        def execute(self):
            return type("Response", (), {"data": draft})()

    class DB:
        def table(self, name):
            return Query(name)

    class Client:
        async def list_posts(self, **_kwargs):
            return [{
                "id": "post-1",
                "integration": "integration-li",
                "state": remote_state,
                "releaseURL": "https://social.example/post-1" if confirmed else None,
            }]

    monkeypatch.setattr(postiz_publisher, "get_db", lambda: DB())
    monkeypatch.setattr(postiz_publisher, "PostizClient", Client)

    result = await postiz_publisher.reconcile_publication(
        "brand-1", "draft-1", {"linkedin": "post-1"}
    )

    assert result["status"] == expected_status
    assert result["publication_confirmed"] is confirmed
    assert updates[0][1]["status"] == expected_status
