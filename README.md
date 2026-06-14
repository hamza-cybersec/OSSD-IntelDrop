# IntelDrop

**Automated SaaS Pricing & Feature Intelligence Watchdog**

IntelDrop is an open-source competitive-intelligence tool that monitors
publicly accessible SaaS pricing and feature pages over time. It captures
snapshots, stores their history in a relational database, retrieves archived
versions from the Internet Archive, and uses an AI model to summarise what
changed between captures — surfacing price increases, plan restructuring, and
features moving between tiers in one dashboard.

> Academic semester project. It only targets **publicly accessible** pricing
> pages and is built as a prototype, not a production service.

---

## Team & responsibilities

| Member | Student ID | Role | Owns |
|--------|-----------|------|------|
| Hamiz Ahmed Khan | F2024408221 | Database Architect & Backend Infrastructure | `app/database/`, `app/routes/`, `app/__init__.py`, schema & SQL |
| Mohammad Hamza Ahmed | F2024408224 | Browser Automation & API Integration | `app/scraper/` (Playwright, Wayback Machine, Groq) |
| Haider Sohail | F2024408219 | Front-End UI & UX | `app/templates/`, `app/static/` (Tailwind dashboard) |

The orchestration in `app/services/monitor.py` connects the backend and
scraper modules.

---

## Architecture at a glance

```
            ┌──────────────┐   live page    ┌─────────────────┐
            │  Playwright  │ ─────────────▶ │                 │
            │   scraper    │                │   monitor       │
            └──────────────┘                │  (services/)    │
            ┌──────────────┐  archived page │                 │
            │   Wayback    │ ─────────────▶ │  scrape→store→  │
            │   Machine    │                │  diff→summarise │
            └──────────────┘                └────────┬────────┘
            ┌──────────────┐   summary               │ store
            │  Groq / Llama│ ◀───────────────────────┘
            └──────────────┘                          ▼
                                              ┌─────────────────┐
       Flask + Tailwind dashboard  ◀───────── │ SQLite database │
                                              └─────────────────┘
```

See [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) for the full breakdown.

---

## Quick start

### 1. Clone and create a virtual environment

```bash
git clone https://github.com/<your-org-or-user>/inteldrop.git
cd inteldrop
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
python -m playwright install chromium      # one-time browser download
```

### 3. Configure environment (optional)

```bash
cp .env.example .env
# Edit .env to add a GROQ_API_KEY if you want AI summaries.
# Without a key, IntelDrop uses a built-in diff summariser instead.
```

### 4. Run

```bash
# Optional: load demo data so the dashboard isn't empty
python scripts/seed_demo_data.py

python run.py
# open http://127.0.0.1:5000
```

The database is created automatically on first run at
`instance/inteldrop.sqlite3`.

---

## Using the app

- **Dashboard** — add a pricing page to the watchlist, see counters and the
  recent-change feed, and trigger a scan on any tracked page.
- **Company page** — a timeline of detected changes and a ledger of every
  stored snapshot. "Scan now" captures the live page; "Import from Wayback"
  pulls an archived capture for historical comparison.
- **Audit console** — run live or Wayback scans and review the run history,
  including failures.

---

## Tests

```bash
pip install pytest
pytest
```

The suite covers the data-access layer (`tests/test_database.py`) and the
AI/diff fallback logic (`tests/test_diff.py`). The diff summariser runs fully
offline, so tests need no network or API key.

---

## GitHub workflow

This project is developed collaboratively on GitHub. The steps below cover the
first push and the day-to-day flow.

### First-time setup (run once, by whoever creates the repo)

1. Create an **empty** repository on GitHub named `inteldrop` (no README/license,
   so it doesn't conflict with this one).
2. From the project folder:

```bash
git init
git add .
git commit -m "Initial commit: IntelDrop project scaffold"
git branch -M main
git remote add origin https://github.com/<your-org-or-user>/inteldrop.git
git push -u origin main
```

> If the repo already has the local history created for you, skip `git init`
> and the initial `commit`; just add the remote and push:
> ```bash
> git remote add origin https://github.com/<your-org-or-user>/inteldrop.git
> git push -u origin main
> ```

### Everyone else clones and works on branches

```bash
git clone https://github.com/<your-org-or-user>/inteldrop.git
cd inteldrop
git checkout -b feature/<short-description>
# ...make changes...
git add .
git commit -m "Describe what changed"
git push -u origin feature/<short-description>
# then open a Pull Request on GitHub
```

See [`docs/CONTRIBUTING.md`](docs/CONTRIBUTING.md) for branch naming, commit
message conventions, and the per-member ownership map.

---

## Project layout

```
inteldrop/
├── run.py                     # entry point
├── requirements.txt
├── .env.example
├── app/
│   ├── __init__.py            # Flask application factory
│   ├── database/              # schema, connection, data-access layer  (Hamiz)
│   ├── scraper/               # Playwright, Wayback, Groq               (Hamza)
│   ├── services/              # scrape→store→diff→summarise pipeline
│   ├── routes/                # HTML + JSON API blueprints              (Hamiz)
│   ├── templates/             # Tailwind dashboard                      (Haider)
│   └── static/                # CSS + JS                                (Haider)
├── scripts/seed_demo_data.py  # populate demo data, no network needed
├── tests/                     # pytest suite
└── docs/                      # architecture & contributing guides
```

---

## Tech stack

Python · Flask · Playwright · SQLite · Tailwind CSS · Groq (Llama) API ·
Internet Archive Wayback Machine API · Git/GitHub.

## License

Released for academic and open-source learning purposes. Add a `LICENSE` file
(e.g. MIT) before publishing publicly.
