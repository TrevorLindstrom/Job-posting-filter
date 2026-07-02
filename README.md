# Job Posting Filter

A free, local job-search assistant. You set an **area** (a city and a radius) and
your **target roles**, and it finds matching jobs — local to that area or fully
remote — scores each one against your résumé, filters out low-paying and off-field
listings, and for each match shows the **key topics to cover** on your résumé and
in your cover letter. You write the actual documents yourself. It runs entirely on
your own computer: **no paid service and no per-use cost.** Nothing is ever
submitted automatically — you review everything and apply yourself.

## Features

- **Any area:** search near any city within a radius you choose, plus fully-remote jobs.
- **Legal sources only:** free aggregator APIs (Adzuna, JSearch/Google-for-Jobs which
  covers Indeed & LinkedIn listings, and Remotive) — no scraping.
- **Smart matching:** keeps only jobs whose title matches your target roles, hides
  off-field titles (sales, marketing, etc.), and enforces a pay floor.
- **De-duplication:** collapses the same job re-posted by different staffing agencies.
- **Topics to cover:** for each job, a checklist of the skills/requirements to
  emphasize on your résumé (and which your résumé already shows), plus the points to
  make in your cover letter — so you can write strong, honest documents yourself.
- **Review UI:** a local web page to sort, filter by role type (Backend, Frontend,
  Full Stack, AI/ML, DevOps, Security, …), save jobs for later, skip, and track
  what you've applied to.

## First-time setup (once)

1. **Double-click `setup.bat`.** It installs the components and creates your `.env`
   settings file. (If Windows warns, choose "More info → Run anyway".)

2. **Set your area.** Open `.env` (right-click → Open with → Notepad) and set:
   - `JOB_LOCATION` — your city, e.g. `Austin, TX`
   - `RADIUS_MILES` — how far to search, e.g. `20`
   - Optional `NEARBY_CITIES` — nearby towns for a stricter local filter.

3. **List your target roles.** Open `target_roles.txt` and put the job titles you
   want, one per line (e.g. `software engineer`, `full stack`, `data analyst`).
   Only jobs whose title matches these show up.

4. **Add your résumé.** Drop your résumé (PDF or Word) into the `resume` folder.

5. **(Optional) free job-source keys.** Not required — the tool pulls **remote** jobs
   with nothing set up. To also get **local** jobs, add the free Adzuna key. See
   `GET_API_KEYS.md`.

## Using it

- **Double-click `start.bat`.** Your browser opens the review page.
- Click **Find new jobs** to pull and score fresh listings.
- **Sort** and **filter by role type** at the top. **★ Save** bookmarks a job;
  **✕ Skip** removes one.
- Click a job to see the **topics to cover** for its résumé and cover letter,
  and **⬇ Download** them as notes to guide your writing.
- Click **📎 Apply** to open the posting, then attach your own documents and submit.

## Settings reference (`.env`)

| Setting | What it does |
|---|---|
| `JOB_LOCATION` | The city/area to search near (e.g. `Denver, CO`). |
| `RADIUS_MILES` | Search radius around that location. |
| `NEARBY_CITIES` | Optional comma-separated nearby towns (backstop local filter). |
| `MATCH_THRESHOLD` | Minimum match score (0–100) to shortlist a job. |
| `SALARY_MIN_YEAR` / `SALARY_MIN_HOUR` | Hide jobs known to pay below these. |
| `SALARY_SHOW_UNKNOWN` | `true` = still show jobs that list no pay; `false` = hide them. |
| `ADZUNA_APP_ID` / `ADZUNA_APP_KEY` / `RAPIDAPI_KEY` | Optional free job-source keys. |

Target job titles live in `target_roles.txt` (off-field exclusions in `exclude_titles.txt`).

## Prefer commands?

```
python -m jobasst run      # find + score jobs
python -m jobasst web      # open the review page
python -m jobasst status   # quick counts
```

## Where things are

- `resume/` — your résumé (not shared)
- `data/jobasst.db` — the local database (not shared)
- `.env` — your settings and optional keys (not shared)
