"""JSearch (RapidAPI) — aggregates Google for Jobs, which indexes Indeed,
LinkedIn, ZipRecruiter, Glassdoor and company sites. Legal, licensed access to
those listings without scraping. Free tier at:
https://rapidapi.com/letscrape-6bRBa3QguO5/api/jsearch"""
from __future__ import annotations

import requests

from .. import config
from . import base

API = "https://jsearch.p.rapidapi.com/search"
NAME = "jsearch"


def available() -> bool:
    return bool(config.RAPIDAPI_KEY)


def _query_terms(queries: list[str]) -> list[str]:
    # JSearch requires a query, so fall back to a generic one if we have no roles.
    return queries or ["jobs"]


def fetch(queries: list[str]) -> list[dict]:
    if not available():
        return []
    headers = {
        "X-RapidAPI-Key": config.RAPIDAPI_KEY,
        "X-RapidAPI-Host": "jsearch.p.rapidapi.com",
    }
    out: list[dict] = []
    for term in _query_terms(queries):
        # Two passes: local to Mauldin, and remote.
        for scope in (f"{term} in {config.JOB_LOCATION}", f"{term} remote"):
            params = {"query": scope, "page": "1", "num_pages": "1"}
            try:
                r = requests.get(API, headers=headers, params=params, timeout=30)
                r.raise_for_status()
                data = r.json().get("data", []) or []
            except Exception:
                continue
            for j in data:
                city = j.get("job_city") or ""
                state = j.get("job_state") or ""
                loc = ", ".join(x for x in (city, state) if x)
                out.append(base.posting(
                    NAME, j.get("job_id"),
                    url=j.get("job_apply_link", ""),
                    title=j.get("job_title", ""),
                    company=j.get("employer_name", ""),
                    location="Remote" if j.get("job_is_remote") else loc,
                    remote=bool(j.get("job_is_remote")),
                    description=base.clean(j.get("job_description")),
                    salary=_salary(j),
                    posted_at=j.get("job_posted_at_datetime_utc", ""),
                ))
    return out


def _salary(j: dict) -> str:
    lo, hi = j.get("job_min_salary"), j.get("job_max_salary")
    if lo:
        return f"${int(lo):,}–${int(hi or lo):,}"
    return ""
