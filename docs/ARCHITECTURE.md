# Architecture

IntelDrop follows a modular, pipeline-based design. Each module has a single
responsibility and a clear owner, which maps directly onto the proposal's team
roles.

## Modules

### 1. Database layer — `app/database/` (Hamiz Ahmed Khan)

- `schema.sql` — four tables: `companies`, `snapshots`, `changes`, `audit_runs`,
  with foreign keys and indexes for the common dashboard queries.
- `db.py` — connection lifecycle. One connection per Flask request, stored on
  the app context and closed at teardown. Foreign-key enforcement is enabled
  per connection (SQLite turns it off by default).
- `models.py` — the data-access layer. Every SQL statement lives here; the rest
  of the app calls these functions rather than writing inline SQL.

**Why SQLite:** lightweight, zero-config, and well suited to a single-node
academic prototype. The data-access layer hides the engine, so a swap to
PostgreSQL later would touch only `db.py`/`models.py`.

### 2. Scraper & API integration — `app/scraper/` (Mohammad Hamza Ahmed)

- `browser_scraper.py` — renders a page in headless Chromium via Playwright and
  extracts clean visible text. Playwright is imported lazily so the rest of the
  app runs even where browsers aren't installed; if it's missing, a clear
  `ScraperUnavailable` error is raised instead of crashing.
- `wayback.py` — queries the Internet Archive "available" API for the archived
  capture closest to a date, then downloads and de-tags it. Calls use explicit
  timeouts and a single retry.
- `ai_analysis.py` — sends old/new snapshot pairs to the Groq (Llama) API and
  parses a structured JSON verdict (`has_changes`, `severity`, `summary`). When
  no API key is set or the call fails, it falls back to a deterministic
  `difflib` summary, so the pipeline always produces a result.

### 3. Orchestration — `app/services/monitor.py`

Ties the modules together:

```
run_audit():           scrape live → store snapshot → diff vs previous → AI summary → store change
backfill_from_wayback(): fetch archived capture → store snapshot → diff → summary → store change
```

Every run is wrapped in an `audit_runs` row so successes and failures both show
up in the console. The service takes a plain `sqlite3` connection, so it can be
driven from a request, a CLI command, or a test.

### 4. Web layer — `app/routes/` (Hamiz Ahmed Khan)

- `main.py` — HTML pages: dashboard, company detail, audit console.
- `api.py` — JSON API under `/api` consumed by the dashboard's JavaScript.

### 5. Frontend — `app/templates/` + `app/static/` (Haider Sohail)

Server-rendered Jinja templates styled with Tailwind CSS (via CDN for the
prototype). A small amount of vanilla JS calls the JSON API to add companies
and trigger scans without a full page reload. The visual language is a dark
"monitoring console": severity-coded chips (info/minor/major) encode how
significant a detected change is.

## Request lifecycle (example: "Scan now")

1. User clicks **Scan now** → JS `POST /api/companies/<id>/audit`.
2. `api.py` calls `services.run_audit()`.
3. The service scrapes the live page (`scraper.scrape_page`), stores a snapshot
   (`models.add_snapshot`), and looks up the previous snapshot.
4. Old + new text go to `scraper.analyze_changes` (Groq or local diff).
5. The summary is stored as a `changes` row and the `audit_runs` row is closed.
6. JS reloads; the new change appears in the feed.

## Data model

```
companies (1) ──< snapshots (N)
companies (1) ──< changes   (N)   changes.old_snapshot_id / new_snapshot_id → snapshots.id
companies (1) ──< audit_runs(N)
```

Timestamps are ISO-8601 UTC strings so they sort lexicographically. Snapshot
content is hashed (sha256) so identical captures are easy to detect.
