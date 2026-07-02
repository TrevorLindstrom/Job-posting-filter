"""Stage 1 — fetch postings from all available sources, filter to
'near Mauldin OR remote', de-duplicate, and store new ones."""
from __future__ import annotations

import json
import re

from . import config, db, keywords, resume as resume_mod, sources
from .sources import base

_TERMS_CACHE = config.DATA_DIR / "search_terms.json"

_COMPANY_NOISE = {"inc", "llc", "corp", "co", "the", "group", "staffing", "solutions",
                  "technologies", "technology", "systems", "a", "an", "of", "c", "o"}


def _norm_title(title: str) -> str:
    t = (title or "").lower()
    t = re.sub(r"^\s*updated:\s*", "", t)      # drop "Updated:" prefixes
    t = re.sub(r"\(.*?\)", " ", t)             # drop "(Hybrid)", "(city)", "(12345)"
    t = re.sub(r"[-#–—]\s*\d+", " ", t)        # drop req numbers "- 29025"
    t = re.sub(r"\b\d{4,}\b", " ", t)          # drop stray long numbers
    t = re.sub(r"[^a-z0-9]+", " ", t)          # punctuation -> space
    return " ".join(t.split())


def _norm_company(company: str) -> str:
    c = re.sub(r"[^a-z0-9 ]+", " ", (company or "").lower())
    words = [w for w in c.split() if w not in _COMPANY_NOISE]
    return words[0] if words else c.strip()


def _desc_fingerprint(description: str) -> tuple:
    """A coarse signature of a job description: its most frequent keywords,
    sorted. Two postings of the SAME job (agencies copy the text) share it;
    two genuinely different jobs with the same title do not."""
    return tuple(sorted(keywords.top_keywords(description or "", 20)))


def _dedup_key(title: str, company: str, location: str = "", remote: int = 0,
               description: str = "") -> tuple:
    """What counts as 'the same job'.

    If there's enough description to fingerprint, use title + description
    signature — this catches the same posting cross-listed by different staffing
    agencies without merging distinct jobs that merely share a title. If the
    description is too short to fingerprint, fall back to title + core company."""
    t = _norm_title(title)
    if len((description or "").strip()) >= 200:
        return ("desc", t, _desc_fingerprint(description))
    return ("co", t, _norm_company(company))


def _search_terms() -> list[str]:
    """What to search the job sites for. Prefer the roles YOU set in
    target_roles.txt; otherwise fall back to keywords from the résumé."""
    targets = config.target_titles()
    if targets:
        return targets
    if _TERMS_CACHE.exists():
        try:
            return json.loads(_TERMS_CACHE.read_text())
        except Exception:
            pass
    text = resume_mod.load_resume()
    terms = keywords.resume_terms(text) if text else []
    if terms:
        _TERMS_CACHE.write_text(json.dumps(terms, indent=2))
    return terms


def _keep(p: dict) -> bool:
    """Keep a posting only if it's remote, trusted-local, or names a nearby town."""
    return bool(p["remote"]) or p["_trusted_location"] or base.is_nearby(p["location"])


def run(refresh_terms: bool = False) -> dict:
    if refresh_terms and _TERMS_CACHE.exists():
        _TERMS_CACHE.unlink()
    terms = _search_terms()

    seen: dict[tuple, dict] = {}
    per_source: dict[str, int] = {}
    for src in sources.ALL:
        try:
            postings = src.fetch(terms)
        except Exception:
            postings = []
        per_source[src.NAME] = len(postings)
        for p in postings:
            if not _keep(p):
                continue
            # De-dupe (collapses req-number and staffing-agency repeats).
            seen.setdefault(
                _dedup_key(p["title"], p["company"], p["location"], p["remote"],
                           p["description"]), p)

    added = 0
    with db.session() as conn:
        for p in seen.values():
            cur = conn.execute(
                "INSERT OR IGNORE INTO jobs "
                "(source, external_id, url, title, company, location, remote, "
                " description, salary, posted_at) VALUES (?,?,?,?,?,?,?,?,?,?)",
                (p["source"], p["external_id"], p["url"], p["title"], p["company"],
                 p["location"], p["remote"], p["description"], p["salary"], p["posted_at"]),
            )
            added += cur.rowcount
    collapsed = dedupe_existing()
    return {"terms": terms, "per_source": per_source, "kept": len(seen),
            "added": added, "collapsed": collapsed}


def dedupe_existing() -> int:
    """Collapse duplicate jobs already stored: keep one per (title, company),
    mark the rest 'duplicate' so they drop off the list. Returns count hidden."""
    with db.session() as conn:
        rows = conn.execute(
            "SELECT id, title, company, location, remote, description, salary, status "
            "FROM jobs WHERE status NOT IN ('skip', 'duplicate')").fetchall()
    groups: dict[tuple, list] = {}
    for r in rows:
        key = _dedup_key(r["title"], r["company"], r["location"], r["remote"],
                         r["description"])
        groups.setdefault(key, []).append(r)

    collapsed = 0
    with db.session() as conn:
        for items in groups.values():
            if len(items) < 2:
                continue
            # Keep the best: prefer a shortlisted one, then one with salary, then oldest.
            items.sort(key=lambda r: (r["status"] != "pursue", r["salary"] == "", r["id"]))
            for r in items[1:]:
                conn.execute("UPDATE jobs SET status='duplicate' WHERE id=?", (r["id"],))
                conn.execute("UPDATE applications SET status='withdrawn' "
                             "WHERE job_id=? AND status='shortlisted'", (r["id"],))
                collapsed += 1
    return collapsed
