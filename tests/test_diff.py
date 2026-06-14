"""Tests for the AI analysis module's offline diff fallback (Hamza's module)."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.scraper import analyze_changes  # noqa: E402
from app.scraper.browser_scraper import clean_text  # noqa: E402


def test_identical_snapshots_report_no_change():
    text = "Pro plan: $15 / month\nFree plan: 3 projects"
    result = analyze_changes(text, text, api_key=None)
    assert result.has_changes is False
    assert result.used_ai is False


def test_price_change_is_detected():
    old = "Pro plan: $15 / month\nFree plan: 3 projects"
    new = "Pro plan: $19 / month\nFree plan: 3 projects"
    result = analyze_changes(old, new, api_key=None)
    assert result.has_changes is True
    assert "19" in result.summary or "added" in result.summary.lower()


def test_large_diff_marked_major():
    old = "\n".join(f"line {i}" for i in range(5))
    new = "\n".join(f"changed {i}" for i in range(20))
    result = analyze_changes(old, new, api_key=None)
    assert result.severity == "major"


def test_clean_text_collapses_whitespace():
    raw = "Plan A\n\n\n   $9   per   month   \n\n   Plan B"
    cleaned = clean_text(raw)
    assert "   " not in cleaned
    assert "\n\n\n" not in cleaned
    assert "Plan A" in cleaned and "Plan B" in cleaned
