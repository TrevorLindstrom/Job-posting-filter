"""Central configuration. Reads settings from the .env file and defines
project-wide constants. Nothing here talks to the network.

This version is 100% free and local — there is no paid AI service. Matching and
résumé tailoring are done with keyword logic that runs on your computer."""
from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

# Project root = the "Apply" folder that contains this package.
ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")

DATA_DIR = ROOT / "data"
RESUME_DIR = ROOT / "resume"
DATA_DIR.mkdir(exist_ok=True)
RESUME_DIR.mkdir(exist_ok=True)

DB_PATH = DATA_DIR / "jobasst.db"

# --- Optional, FREE job-source keys (no credit card, no charge) ---
ADZUNA_APP_ID = os.getenv("ADZUNA_APP_ID", "")
ADZUNA_APP_KEY = os.getenv("ADZUNA_APP_KEY", "")
RAPIDAPI_KEY = os.getenv("RAPIDAPI_KEY", "")

# --- Search settings ---
JOB_LOCATION = os.getenv("JOB_LOCATION", "Mauldin, SC")
RADIUS_MILES = int(os.getenv("RADIUS_MILES", "20"))
# Keep on-target jobs whose match score is at/above this (0-100). On-target jobs
# score 45+, so the default shows all of them; raise it to be pickier.
MATCH_THRESHOLD = int(os.getenv("MATCH_THRESHOLD", "45"))

# --- Pay floor: hide jobs known to pay below these ---
SALARY_MIN_YEAR = int(os.getenv("SALARY_MIN_YEAR", "65000"))
SALARY_MIN_HOUR = float(os.getenv("SALARY_MIN_HOUR", "50"))
# Jobs that don't state any pay: True = still show them (default), False = hide.
SALARY_SHOW_UNKNOWN = os.getenv("SALARY_SHOW_UNKNOWN", "true").lower() != "false"

# Nearby towns, used as a backstop location filter for job sources that don't
# filter by radius themselves. Set NEARBY_CITIES in .env (comma-separated) to your
# own area; the default below covers the Greenville, SC / Mauldin area.
_DEFAULT_NEARBY = [
    "mauldin", "greenville", "simpsonville", "greer", "taylors", "easley",
    "mauldin sc", "greenville sc", "fountain inn", "piedmont", "five forks",
    "wade hampton", "berea", "gantt", "golden strip",
]
NEARBY_CITIES = [c.strip().lower() for c in os.getenv("NEARBY_CITIES", "").split(",")
                 if c.strip()] or _DEFAULT_NEARBY


TARGET_FILE = ROOT / "target_roles.txt"
EXCLUDE_FILE = ROOT / "exclude_titles.txt"

# Off-field titles dropped by default (you can override in exclude_titles.txt).
DEFAULT_EXCLUDE = [
    "sales", "marketing", "account executive", "account manager",
    "business development", "recruiter", "recruiting", "insurance agent",
    "realtor", "nurse", "driver", "cashier", "server", "teacher",
]


def _read_lines(path) -> list[str]:
    if not path.exists():
        return []
    out = []
    for line in path.read_text(encoding="utf-8", errors="ignore").splitlines():
        line = line.strip()
        if line and not line.startswith("#"):
            out.append(line.lower())
    return out


def target_titles() -> list[str]:
    """Job-title words/phrases you WANT (from target_roles.txt). A job is kept
    only if its title contains one of these."""
    return _read_lines(TARGET_FILE)


def exclude_titles() -> list[str]:
    """Off-field title words that are always dropped."""
    return list(dict.fromkeys(_read_lines(EXCLUDE_FILE) + DEFAULT_EXCLUDE))


# Role categories for filtering the shortlist. Label -> words that (in a title)
# put a job in that bucket. A job can be in more than one.
ROLE_CATEGORIES = [
    ("Full Stack", ["full stack", "fullstack"]),
    ("Frontend", ["front end", "frontend", "ui developer", "ui software",
                  "ui engineer", "react", "angular"]),
    ("Backend", ["back end", "backend", ".net", "server side", "node"]),
    ("AI / ML", ["ai engineer", "ai ml", "machine learning", "ml engineer",
                 "artificial intelligence", "llm", "ai engineering", "ai architect"]),
    ("Data", ["data engineer", "data scientist", "data science", "analytics"]),
    ("DevOps", ["devops", "dev ops", "site reliability", "platform engineer",
                "infrastructure engineer", "cloud engineer", "kubernetes", "ci cd"]),
    ("Security", ["security engineer", "cybersecurity", "cyber security", "infosec",
                  "security analyst", "application security", "appsec",
                  "security architect", "penetration test", "soc analyst"]),
    ("Embedded", ["embedded", "firmware"]),
    ("Mobile", ["ios", "android", "mobile developer"]),
    ("Software Engineer", ["software engineer", "software developer",
                           "software development"]),
]


def advisories() -> list[str]:
    """Non-blocking suggestions. The tool runs with zero keys (remote jobs);
    adding the free Adzuna key unlocks local Mauldin listings."""
    tips = []
    if not target_titles():
        tips.append("Add the job titles you want to 'target_roles.txt' so only "
                    "on-target jobs are shortlisted.")
    if not (ADZUNA_APP_ID and ADZUNA_APP_KEY):
        tips.append("Add the free Adzuna key to see LOCAL (near-Mauldin) jobs. "
                    "Without it you'll still get remote jobs.")
    return tips
