"""Stage 2 — score every unscored posting against the résumé (locally, by
keyword overlap) and shortlist the ones above the threshold."""
from __future__ import annotations

from . import config, db, keywords, resume as resume_mod, salary


def _reason(result: dict) -> str:
    if result["gate"] == "excluded":
        return f"Off-field title (contains '{result['hit']}') — excluded."
    if result["gate"] == "off_target":
        return "Title doesn't match your target roles — excluded."
    matched = result["matched"][:6]
    lead = f"On-target ({result['hit']})" if result.get("hit") else "On-target"
    if matched:
        return f"{lead}; overlaps your résumé on: {', '.join(matched)}."
    return f"{lead}."


def run(rescore_all: bool = False) -> dict:
    text = resume_mod.load_resume()
    if not text:
        return {"error": "no_resume"}

    targets = config.target_titles()
    excludes = config.exclude_titles()

    where = "status NOT IN ('skip','duplicate')" if rescore_all else "status = 'new'"
    with db.session() as conn:
        rows = conn.execute(f"SELECT * FROM jobs WHERE {where}").fetchall()

    scored = shortlisted = 0
    for row in rows:
        job = dict(row)
        result = keywords.match(text, job.get("title", ""), job.get("description", ""),
                                targets, excludes)
        s = result["score"]
        pay_ok = salary.passes_floor(job.get("salary", ""))
        pursue = s >= config.MATCH_THRESHOLD and pay_ok
        reason = _reason(result)
        if s >= config.MATCH_THRESHOLD and not pay_ok:
            reason = f"Below your pay floor ({job.get('salary')}). " + reason
        with db.session() as conn:
            conn.execute(
                "INSERT OR REPLACE INTO matches (job_id, score, reasons, model) "
                "VALUES (?,?,?,?)",
                (job["id"], s, reason, "keyword"))
            conn.execute("UPDATE jobs SET status=? WHERE id=?",
                         ("pursue" if pursue else "scored", job["id"]))
            if pursue:
                conn.execute(
                    "INSERT OR IGNORE INTO applications (job_id, status) VALUES (?, 'shortlisted')",
                    (job["id"],))
        scored += 1
        shortlisted += 1 if pursue else 0
    return {"scored": scored, "shortlisted": shortlisted}
