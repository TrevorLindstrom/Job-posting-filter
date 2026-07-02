"""The local review web page. Run with:  python -m jobasst web
Then open http://127.0.0.1:5000 in your browser."""
from __future__ import annotations

import re

from flask import (Flask, Response, abort, flash, redirect,
                   render_template, request, url_for)

from .. import (config, db, drafts, export, ingest, match,
                resume as resume_mod, salary)

app = Flask(__name__)
app.secret_key = "local-job-assistant"  # local-only app; not exposed to the internet


def _setup_warnings() -> list[str]:
    warns = []
    if not resume_mod.load_resume():
        warns.append("Add your résumé to the 'resume' folder (PDF or Word) — the tool "
                    "needs it to match and tailor.")
    warns.extend(config.advisories())
    return warns


@app.route("/")
def index():
    with db.session() as conn:
        rows = conn.execute("""
            SELECT j.*, m.score, m.reasons, a.status AS app_status
            FROM jobs j
            JOIN matches m ON m.job_id = j.id
            LEFT JOIN applications a ON a.job_id = j.id
            WHERE j.status = 'pursue'
              AND (a.status IS NULL OR a.status NOT IN
                   ('submitted','interviewing','rejected','offer','withdrawn'))
        """).fetchall()
        counts = {
            "jobs": conn.execute("SELECT COUNT(*) c FROM jobs").fetchone()["c"],
            "ready": conn.execute(
                "SELECT COUNT(*) c FROM applications WHERE status='ready'").fetchone()["c"],
        }

    sort = request.args.get("sort", "match")
    cat = request.args.get("cat", "all")
    jobs = [dict(r) for r in rows]

    # Tag each job with its role categories and count how many per category.
    cat_counts = {label: 0 for label, _ in config.ROLE_CATEGORIES}
    for j in jobs:
        nt = re.sub(r"[-/]", " ", (j.get("title") or "").lower())
        j["_cats"] = [label for label, kws in config.ROLE_CATEGORIES
                      if any(k in nt for k in kws)]
        for c in j["_cats"]:
            cat_counts[c] += 1
    categories = [(label, cat_counts[label]) for label, _ in config.ROLE_CATEGORIES]
    total = len(jobs)

    if cat != "all":
        jobs = [j for j in jobs if cat in j.get("_cats", [])]

    for j in jobs:
        j["_pay"] = salary.annual_value(j.get("salary"))
    if sort == "pay":
        jobs.sort(key=lambda j: j["_pay"], reverse=True)
    elif sort == "newest":
        jobs.sort(key=lambda j: j.get("fetched_at") or "", reverse=True)
    elif sort == "company":
        jobs.sort(key=lambda j: (j.get("company") or "").lower())
    else:  # match (default)
        sort = "match"
        jobs.sort(key=lambda j: j.get("score") or 0, reverse=True)

    return render_template("index.html", jobs=jobs, counts=counts, sort=sort,
                           categories=categories, cat=cat, total=total,
                           warnings=_setup_warnings(), threshold=config.MATCH_THRESHOLD)


APPLIED_STATUSES = ("submitted", "interviewing", "rejected", "offer")


@app.context_processor
def inject_counts():
    with db.session() as conn:
        applied = conn.execute(
            "SELECT COUNT(*) c FROM applications WHERE status IN "
            "('submitted','interviewing','rejected','offer')").fetchone()["c"]
        saved = conn.execute(
            "SELECT COUNT(*) c FROM jobs WHERE saved=1 AND status!='skip'").fetchone()["c"]
    return {"applied_count": applied, "saved_count": saved,
            "job_location": config.JOB_LOCATION}


@app.route("/saved")
def saved():
    with db.session() as conn:
        rows = conn.execute("""
            SELECT j.*, m.score, m.reasons, a.status AS app_status
            FROM jobs j
            LEFT JOIN matches m ON m.job_id = j.id
            LEFT JOIN applications a ON a.job_id = j.id
            WHERE j.saved = 1 AND j.status != 'skip'
            ORDER BY m.score DESC, j.fetched_at DESC
        """).fetchall()
    return render_template("saved.html", jobs=rows)


@app.route("/job/<int:job_id>/save-toggle", methods=["POST"])
def save_toggle(job_id):
    with db.session() as conn:
        conn.execute("UPDATE jobs SET saved = 1 - COALESCE(saved,0) WHERE id=?", (job_id,))
    return redirect(request.referrer or url_for("index"))


@app.route("/applied")
def applied():
    with db.session() as conn:
        rows = conn.execute("""
            SELECT j.*, m.score, a.status AS app_status, a.submitted_at
            FROM jobs j
            JOIN applications a ON a.job_id = j.id
            LEFT JOIN matches m ON m.job_id = j.id
            WHERE a.status IN ('submitted','interviewing','rejected','offer')
            ORDER BY a.submitted_at DESC, a.updated_at DESC
        """).fetchall()
    return render_template("applied.html", jobs=rows)


@app.route("/job/<int:job_id>/status/<status>", methods=["POST"])
def set_status(job_id, status):
    allowed = {"shortlisted", "submitted", "interviewing", "rejected", "offer", "withdrawn"}
    if status in allowed:
        with db.session() as conn:
            conn.execute("UPDATE applications SET status=?, updated_at=datetime('now') "
                         "WHERE job_id=?", (status, job_id))
        flash("Updated.")
    return redirect(request.referrer or url_for("index"))


@app.route("/fetch", methods=["POST"])
def do_fetch():
    r = ingest.run()
    flash(f"Fetched jobs — {r['added']} new added ({r['kept']} kept after filtering).")
    m = match.run()
    if m.get("error") == "no_resume":
        flash("Add your resume so jobs can be scored.")
    else:
        flash(f"Scored {m['scored']} jobs — {m['shortlisted']} shortlisted for you.")
    return redirect(url_for("index"))


@app.route("/job/<int:job_id>")
def job_detail(job_id):
    with db.session() as conn:
        row = conn.execute("""
            SELECT j.*, m.score, m.reasons, a.status AS app_status
            FROM jobs j LEFT JOIN matches m ON m.job_id=j.id
            LEFT JOIN applications a ON a.job_id=j.id WHERE j.id=?
        """, (job_id,)).fetchone()
    if row is None:
        abort(404)
    if not resume_mod.load_resume():
        flash("Add your résumé to the 'resume' folder before generating drafts.")
        return render_template("job.html", job=row, drafts={}, ready=False)
    d = drafts.ensure_drafts(job_id)
    return render_template("job.html", job=row, drafts=d, ready=True)


@app.route("/job/<int:job_id>/save", methods=["POST"])
def save(job_id):
    for kind in ("resume", "cover_letter"):
        if kind in request.form:
            drafts.save_edit(job_id, kind, request.form[kind])
    flash("Saved your edits.")
    return redirect(url_for("job_detail", job_id=job_id))


@app.route("/job/<int:job_id>/approve/<kind>", methods=["POST"])
def approve(job_id, kind):
    if kind in ("resume", "cover_letter"):
        if kind in request.form:  # save current text before approving
            drafts.save_edit(job_id, kind, request.form[kind])
        drafts.approve(job_id, kind)
        flash(f"Approved the {kind.replace('_', ' ')}.")
    return redirect(url_for("job_detail", job_id=job_id))


@app.route("/job/<int:job_id>/regenerate", methods=["POST"])
def regenerate(job_id):
    drafts.ensure_drafts(job_id, regenerate=True)
    flash("Regenerated both drafts.")
    return redirect(url_for("job_detail", job_id=job_id))


@app.route("/job/<int:job_id>/skip", methods=["POST"])
def skip(job_id):
    with db.session() as conn:
        conn.execute("UPDATE jobs SET status='skip' WHERE id=?", (job_id,))
        conn.execute("UPDATE applications SET status='withdrawn' WHERE job_id=?", (job_id,))
    flash("Skipped.")
    return redirect(url_for("index"))


@app.route("/job/<int:job_id>/apply")
def apply(job_id):
    with db.session() as conn:
        job = conn.execute("SELECT * FROM jobs WHERE id=?", (job_id,)).fetchone()
    if job is None:
        abort(404)
    if not resume_mod.load_resume():
        flash("Add your résumé first.")
        return redirect(url_for("index"))
    # Make sure both drafts exist (generates them if you're applying straight
    # from the list without having opened the job first).
    drafts.ensure_drafts(job_id)
    return render_template("apply.html", job=job)


@app.route("/job/<int:job_id>/submitted", methods=["POST"])
def submitted(job_id):
    with db.session() as conn:
        conn.execute("UPDATE applications SET status='submitted', "
                     "submitted_at=datetime('now') WHERE job_id=?", (job_id,))
    flash("Marked as submitted. Good luck!")
    return redirect(url_for("index"))


@app.route("/job/<int:job_id>/download/<kind>")
def download(job_id, kind):
    with db.session() as conn:
        job = conn.execute("SELECT title, company FROM jobs WHERE id=?", (job_id,)).fetchone()
        row = conn.execute("SELECT content FROM drafts WHERE job_id=? AND kind=?",
                           (job_id, kind)).fetchone()
    if row is None:
        abort(404)
    data = export.render_docx(row["content"], kind)
    company = re.sub(r"[^A-Za-z0-9]+", "_", (job["company"] if job else "") or "job").strip("_")
    label = "Resume" if kind == "resume" else "Cover_Letter"
    fname = f"{label}_{company}.docx"
    return Response(
        data,
        mimetype="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        headers={"Content-Disposition": f"attachment; filename={fname}"})
