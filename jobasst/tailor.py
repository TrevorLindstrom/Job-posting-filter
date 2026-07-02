"""'Topics to cover' generator — this version does NOT auto-write documents.

For each job it produces guidance you use to write your own résumé and cover
letter: the key skills/requirements to emphasize (and which ones your résumé
already shows), plus the points to make in a cover letter. You stay the author."""
from __future__ import annotations

from . import keywords


def _pretty(words: list[str]) -> list[str]:
    return [w.upper() if len(w) <= 3 else w.capitalize() for w in words]


def _analyze(resume: str, job: dict):
    """Return (skills you already have, other keywords the job mentions)."""
    job_text = f"{job.get('title', '')} {job.get('description', '')}"
    result = keywords.score(resume, job_text)   # {score, matched, missing}
    return _pretty(result["matched"][:12]), _pretty(result["missing"][:12])


def tailor_resume(resume: str, job: dict) -> str:
    have, gaps = _analyze(resume, job)
    title = job.get("title", "this role")
    company = job.get("company", "")
    out = [f"# Résumé focus — {title}" + (f" at {company}" if company else ""), "",
           "_A checklist of what to emphasize. Write and edit your own résumé to cover these._", ""]
    if have:
        out += ["## Strengths you already have — surface these near the top", ""]
        out += [f"- {h}" for h in have] + [""]
    if gaps:
        out += ["## Also mentioned in the posting — address these if you genuinely can", ""]
        out += [f"- {g}" for g in gaps] + [""]
    out += ["## Tips", "",
            "- Use the posting's exact wording for the skills you have.",
            "- Lead each role with its most relevant accomplishment.",
            "- Quantify results where possible (numbers, %, time or money saved)."]
    return "\n".join(out)


def write_cover_letter(resume: str, template: str, job: dict) -> str:
    have, gaps = _analyze(resume, job)
    title = job.get("title", "this role")
    company = job.get("company", "the company")
    out = [f"# Cover letter points — {title} at {company}", "",
           "_The points to hit — write the letter in your own words._", "",
           "## Opening",
           f"- Say you're applying for the {title} role at {company}, and why it interests you.", "",
           "## Requirements to speak to"]
    out += [f"- {r}" for r in (have + gaps)[:8]] + [""]
    if have:
        out += ["## Proof points to include (your real strengths)"]
        out += [f"- Give a concrete example that shows your {h.lower()}." for h in have[:3]] + [""]
    out += ["## Closing",
            f"- Reiterate your interest in {company} and invite a conversation."]
    return "\n".join(out)
