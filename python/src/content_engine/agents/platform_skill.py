"""Load curated LinkedIn and Instagram writing guidance for prompt templates."""

from __future__ import annotations

import re
from pathlib import Path

_GUIDANCE_PATH = (
    Path(__file__).parent.parent
    / "prompts"
    / "skills"
    / "social_platform_creation.md"
)
_GUIDANCE = _GUIDANCE_PATH.read_text(encoding="utf-8")


def get_platform_guidance(platform: str) -> str:
    """Return shared and channel-specific guidance for supported social platforms."""
    normalized = platform.lower()
    if normalized not in {"linkedin", "instagram"}:
        return ""

    sections = {
        match.group(1).strip().lower(): match.group(2).strip()
        for match in re.finditer(
            r"(?m)^## (Shared|LinkedIn|Instagram)\s*\n(.*?)(?=^## |\Z)",
            _GUIDANCE,
            re.S,
        )
    }
    selected = [sections["shared"], sections[normalized]]
    return "\n\n".join(selected)
