"""Command-line entry point.

    python -m jobasst fetch     # pull new jobs from the sources
    python -m jobasst match     # score new jobs, shortlist the good ones
    python -m jobasst run       # fetch + match in one go
    python -m jobasst web       # start the review web page
    python -m jobasst status    # quick counts
"""
from __future__ import annotations

import sys

from . import config, db, ingest, match


def cmd_fetch():
    print("Fetching jobs (near Mauldin, SC or remote)…")
    for tip in config.advisories():
        print(f"  note: {tip}")
    r = ingest.run()
    print(f"  search terms: {', '.join(r['terms']) or '(none — add your resume)'}")
    for src, n in r["per_source"].items():
        print(f"  {src}: {n} returned")
    print(f"  kept after filtering: {r['kept']}, newly added: {r['added']}")


def cmd_match():
    print("Scoring jobs against your résumé (by keyword)…")
    r = match.run()
    if r.get("error") == "no_resume":
        print("  No resume found. Put your resume in the 'resume' folder first.")
        return
    print(f"  scored: {r['scored']}, shortlisted: {r['shortlisted']}")


def cmd_run():
    cmd_fetch()
    cmd_match()


def cmd_status():
    with db.session() as conn:
        for label, q in [
            ("jobs total", "SELECT COUNT(*) c FROM jobs"),
            ("shortlisted", "SELECT COUNT(*) c FROM jobs WHERE status='pursue'"),
            ("ready to submit",
             "SELECT COUNT(*) c FROM applications WHERE status='ready'"),
        ]:
            print(f"  {label}: {conn.execute(q).fetchone()['c']}")


def cmd_web():
    from .web.app import app
    # Auto-pick up template + code changes without a manual restart.
    app.config["TEMPLATES_AUTO_RELOAD"] = True
    print("Opening the review page at  http://127.0.0.1:5000")
    app.run(port=5000, debug=False, use_reloader=True)


def main():
    cmds = {"fetch": cmd_fetch, "match": cmd_match, "run": cmd_run,
            "status": cmd_status, "web": cmd_web}
    if len(sys.argv) < 2 or sys.argv[1] not in cmds:
        print(__doc__)
        return
    cmds[sys.argv[1]]()


if __name__ == "__main__":
    main()
