"""Remotive — free API of fully-remote jobs. No key required. Covers the
'fully remote' branch of the search."""
from __future__ import annotations

import requests

from . import base

API = "https://remotive.com/api/remote-jobs"
NAME = "remotive"
MAX_TERMS = 6


def available() -> bool:
    return True  # no key needed


def fetch(queries: list[str]) -> list[dict]:
    out: list[dict] = []
    terms = queries[:MAX_TERMS] or [""]
    for term in terms:
        params = {"limit": 50}
        if term:
            params["search"] = term
        try:
            r = requests.get(API, params=params, timeout=30)
            r.raise_for_status()
            jobs = r.json().get("jobs", []) or []
        except Exception:
            continue
        for j in jobs:
            out.append(base.posting(
                NAME, j.get("id"),
                url=j.get("url", ""),
                title=j.get("title", ""),
                company=j.get("company_name", ""),
                location=j.get("candidate_required_location", "Remote"),
                remote=True,
                description=base.clean(j.get("description")),
                salary=j.get("salary", "") or "",
                posted_at=j.get("publication_date", ""),
                trusted_location=True,  # all Remotive jobs are remote
            ))
    return out
