# Contributing

This guide keeps our collaboration consistent and our Git history clean.

## Ownership map

Work in the area you own; coordinate on shared files (`monitor.py`, `README.md`).

| Area | Files | Owner |
|------|-------|-------|
| Database & SQL | `app/database/**`, `tests/test_database.py` | Hamiz |
| Backend routes | `app/routes/**`, `app/__init__.py`, `run.py` | Hamiz |
| Scraper & APIs | `app/scraper/**`, `tests/test_diff.py` | Hamza |
| Orchestration | `app/services/**` | Hamza + Hamiz |
| Frontend | `app/templates/**`, `app/static/**` | Haider |
| Docs | `README.md`, `docs/**` | All |

## Branching

- `main` — always working; protected. No direct pushes once collaborators join.
- Feature branches — `feature/<short-description>` (e.g. `feature/wayback-retry`).
- Fix branches — `fix/<short-description>`.

```bash
git checkout main
git pull
git checkout -b feature/my-thing
# work, commit
git push -u origin feature/my-thing
# open a Pull Request, get one review, then merge
```

## Commit messages

Keep them short and imperative, describing what the commit does:

```
Add Wayback retry on transient failures
Fix snapshot word-count for empty pages
Style: severity chips on the change feed
```

Group related changes into one commit; avoid "misc fixes" dumps.

## Before you push

```bash
pytest                 # tests must pass
python run.py          # app must boot without errors
```

Never commit secrets. `.env` is git-ignored — keep keys there, not in code.

## Pull requests

- One feature/fix per PR.
- At least one teammate reviews before merge.
- Resolve conflicts by rebasing or merging `main` into your branch first.
