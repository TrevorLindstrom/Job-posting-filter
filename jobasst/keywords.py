"""Free, local keyword logic — no AI service.

Used to (1) derive search terms from the résumé, (2) score how well a job
matches the résumé by keyword overlap, and (3) find which of a job's keywords
appear in the résumé (for tailoring)."""
from __future__ import annotations

import re
from collections import Counter

# Common words to ignore, plus job-posting boilerplate that isn't a real skill.
STOPWORDS = set("""
a about above after again against all am an and any are aren't as at be because
been before being below between both but by can cannot could couldn't did didn't
do does doesn't doing don't down during each few for from further had hadn't has
hasn't have haven't having he he'd he'll he's her here here's hers herself him
himself his how how's i i'd i'll i'm i've if in into is isn't it it's its itself
let's me more most mustn't my myself no nor not of off on once only or other ought
our ours ourselves out over own same shan't she she'd she'll she's should
shouldn't so some such than that that's the their theirs them themselves then
there there's these they they'd they'll they're they've this those through to too
under until up very was wasn't we we'd we'll we're we've were weren't what what's
when when's where where's which while who who's whom why why's with won't would
wouldn't you you'd you'll you're you've your yours yourself yourselves
job jobs work working experience experienced years year role position candidate
candidates company team teams ability able strong excellent good great required
require requirements requirement responsibilities responsibility duties duty skills
skill including include includes etc will must new using use used need needs looking
seeking join apply applicant please full time part opportunity opportunities
environment based our we you your day daily within across support provide ensure
help make made like well may also across per within high level provide
""".split())

WORD = re.compile(r"[a-zA-Z][a-zA-Z+#.\-]{1,}")


def tokens(text: str) -> list[str]:
    out = []
    for w in WORD.findall((text or "").lower()):
        w = w.strip(".-")
        if len(w) >= 3 and w not in STOPWORDS:
            out.append(w)
    return out


def top_keywords(text: str, n: int = 25) -> list[str]:
    """The n most frequent meaningful words in a piece of text."""
    return [w for w, _ in Counter(tokens(text)).most_common(n)]


def resume_terms(resume: str, n: int = 8) -> list[str]:
    """Short search phrases derived from the résumé, used to query job sites."""
    return top_keywords(resume, n)


def score(resume: str, job_text: str) -> dict:
    """Keyword-overlap score (0-100) between résumé and a job posting body."""
    job_kw = top_keywords(job_text, 25)
    if not job_kw:
        return {"score": 0, "matched": [], "missing": []}
    resume_set = set(tokens(resume))
    matched = [k for k in job_kw if k in resume_set]
    missing = [k for k in job_kw if k not in resume_set]
    pct = round(100 * len(matched) / len(job_kw))
    return {"score": min(100, pct), "matched": matched, "missing": missing}


def _norm(s: str) -> str:
    """Lowercase and treat -, _, / as spaces so 'full-stack' == 'full stack'."""
    return re.sub(r"[-_/]+", " ", (s or "").lower())


def match(resume: str, title: str, description: str,
          targets: list[str], excludes: list[str]) -> dict:
    """Title-gated match.

    1. If the title contains an EXCLUDED word (sales, marketing, …) → dropped.
    2. If you've set TARGET titles and the title matches none → dropped.
    3. Otherwise, rank by how well the résumé's words overlap the posting.
    """
    ntitle = _norm(title)

    hit_exclude = next((e for e in excludes if _norm(e) in ntitle), None)
    if hit_exclude:
        return {"score": 0, "gate": "excluded", "hit": hit_exclude, "matched": []}

    target_hit = next((t for t in targets if _norm(t) in ntitle), None)
    if targets and not target_hit:
        return {"score": 0, "gate": "off_target", "hit": None, "matched": []}

    base = score(resume, f"{title} {description}")
    # On-target jobs are already the right FIELD, so give them a solid baseline
    # and let skill overlap lift them further. Result reads 45-100.
    final = min(100, 45 + round(0.55 * base["score"]))
    return {"score": final, "gate": "on_target",
            "hit": target_hit, "matched": base["matched"]}
