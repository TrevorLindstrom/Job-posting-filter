"""Adzuna — aggregated listings with true radius search around a location.
Free API key at https://developer.adzuna.com/ . Covers the 20-mile requirement."""
from __future__ import annotations

import requests

from .. import config
from . import base

API = "https://api.adzuna.com/v1/api/jobs/us/search/{page}"
MILES_TO_KM = 1.60934
MAX_PAGES = 3
NAME = "adzuna"


def available() -> bool:
    return bool(config.ADZUNA_APP_ID and config.ADZUNA_APP_KEY)


def fetch(queries: list[str]) -> list[dict]:
    if not available():
        return []
    out: list[dict] = []
    # One empty query pulls everything in the radius; add role queries for coverage.
    terms = list(dict.fromkeys([""] + queries))
    for term in terms:
        for page in range(1, MAX_PAGES + 1):
            params = {
                "app_id": config.ADZUNA_APP_ID,
                "app_key": config.ADZUNA_APP_KEY,
                "where": config.JOB_LOCATION,
                "distance": round(config.RADIUS_MILES * MILES_TO_KM),
                "results_per_page": 50,
                "content-type": "application/json",
            }
            if term:
                params["what"] = term
            try:
                r = requests.get(API.format(page=page), params=params, timeout=30)
                r.raise_for_status()
                results = r.json().get("results", [])
            except Exception:
                break
            if not results:
                break
            for j in results:
                loc = (j.get("location") or {}).get("display_name", "")
                salary = ""
                if j.get("salary_min"):
                    salary = f"${int(j['salary_min']):,}–${int(j.get('salary_max', j['salary_min'])):,}"
                out.append(base.posting(
                    NAME, j.get("id"),
                    url=j.get("redirect_url", ""),
                    title=j.get("title", ""),
                    company=(j.get("company") or {}).get("display_name", ""),
                    location=loc,
                    remote="remote" in (j.get("title", "") + loc).lower(),
                    description=base.clean(j.get("description")),
                    salary=salary,
                    posted_at=j.get("created", ""),
                    trusted_location=True,  # Adzuna already filtered by radius
                ))
    return out
