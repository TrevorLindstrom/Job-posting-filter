"""Shared helpers for job sources."""
from __future__ import annotations

import html
import re

from .. import config


def clean(text: str | None) -> str:
    """Strip HTML tags/entities from a description into readable plain text."""
    if not text:
        return ""
    text = re.sub(r"<br\s*/?>", "\n", text, flags=re.I)
    text = re.sub(r"</p>", "\n\n", text, flags=re.I)
    text = re.sub(r"<[^>]+>", "", text)
    text = html.unescape(text)
    return re.sub(r"\n{3,}", "\n\n", text).strip()


def is_nearby(location: str | None) -> bool:
    """True if the location text names a town within ~20 miles of Mauldin, SC."""
    loc = (location or "").lower()
    return any(city in loc for city in config.NEARBY_CITIES)


def posting(source: str, external_id: str, **kw) -> dict:
    """Normalize one posting into the shape the database expects."""
    return {
        "source": source,
        "external_id": str(external_id),
        "url": kw.get("url", ""),
        "title": kw.get("title", ""),
        "company": kw.get("company", ""),
        "location": kw.get("location", ""),
        "remote": 1 if kw.get("remote") else 0,
        "description": kw.get("description", ""),
        "salary": kw.get("salary", ""),
        "posted_at": kw.get("posted_at", ""),
        # trusted_location: source already filtered by radius, so keep as-is.
        "_trusted_location": kw.get("trusted_location", False),
    }
