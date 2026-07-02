"""Stages 3 & 4 — generate the tailored résumé and cover letter for a job,
locally and for free. Generated lazily (only when you open a job)."""
from __future__ import annotations

from . import db, resume as resume_mod, tailor


def _get(conn, job_id: int, kind: str):
    return conn.execute(
        "SELECT * FROM drafts WHERE job_id=? AND kind=?", (job_id, kind)).fetchone()


def ensure_drafts(job_id: int, regenerate: bool = False) -> dict:
    """Return {'resume': ..., 'cover_letter': ...} draft rows, generating if needed."""
    with db.session() as conn:
        job = conn.execute("SELECT * FROM jobs WHERE id=?", (job_id,)).fetchone()
        if job is None:
            return {}
        job = dict(job)
        existing = {k: _get(conn, job_id, k) for k in ("resume", "cover_letter")}

    resume_text = resume_mod.load_resume()
    template = resume_mod.load_cover_template() or resume_mod.DEFAULT_COVER_TEMPLATE
    engine = "topics"

    result = {}
    for kind, generator in (
        ("resume", lambda: tailor.tailor_resume(resume_text, job)),
        ("cover_letter", lambda: tailor.write_cover_letter(resume_text, template, job)),
    ):
        if existing[kind] and not regenerate:
            result[kind] = dict(existing[kind])
            continue
        content = generator()
        with db.session() as conn:
            conn.execute(
                "INSERT INTO drafts (job_id, kind, content, model) VALUES (?,?,?,?) "
                "ON CONFLICT(job_id, kind) DO UPDATE SET content=excluded.content, "
                "status='draft', created_at=datetime('now'), reviewed_at=NULL",
                (job_id, kind, content, engine))
            conn.execute("UPDATE applications SET status='drafting', updated_at=datetime('now') "
                         "WHERE job_id=? AND status='shortlisted'", (job_id,))
            result[kind] = dict(_get(conn, job_id, kind))
    return result


def save_edit(job_id: int, kind: str, content: str) -> None:
    with db.session() as conn:
        conn.execute("UPDATE drafts SET content=? WHERE job_id=? AND kind=?",
                     (content, job_id, kind))


def approve(job_id: int, kind: str) -> None:
    with db.session() as conn:
        conn.execute("UPDATE drafts SET status='approved', reviewed_at=datetime('now') "
                     "WHERE job_id=? AND kind=?", (job_id, kind))
        rows = conn.execute(
            "SELECT kind, status FROM drafts WHERE job_id=?", (job_id,)).fetchall()
        statuses = {r["kind"]: r["status"] for r in rows}
        if statuses.get("resume") == "approved" and statuses.get("cover_letter") == "approved":
            conn.execute("UPDATE applications SET status='ready', updated_at=datetime('now') "
                         "WHERE job_id=?", (job_id,))
