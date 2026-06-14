"""
Playwright-based browser scraper.

Owner: Mohammad Hamza Ahmed (Browser Automation & API Integration Engineer)

Loads a SaaS pricing page in a headless Chromium browser, waits for the page
to settle, and extracts clean, human-readable text. Using a real browser lets
us handle JavaScript-rendered pricing tables that a plain ``requests`` fetch
would miss.

The Playwright import is deferred so the rest of the application (database,
routes, tests) can run in environments where browsers are not installed. If
Playwright is unavailable, :func:`scrape_page` raises ``ScraperUnavailable``
with an actionable message instead of crashing at import time.
"""
from __future__ import annotations

import re
from dataclasses import dataclass


class ScraperUnavailable(RuntimeError):
    """Raised when Playwright / its browsers are not installed."""


@dataclass
class ScrapeResult:
    url: str
    text: str
    title: str


# Boilerplate selectors we strip before extracting visible text.
_NOISE_SELECTORS = ["script", "style", "noscript", "svg", "iframe", "header nav", "footer"]
_WS_RE = re.compile(r"[ \t]+")
_BLANKLINE_RE = re.compile(r"\n{3,}")


def clean_text(raw: str) -> str:
    """Collapse whitespace and trim blank lines so diffs stay meaningful."""
    lines = [_WS_RE.sub(" ", line).strip() for line in raw.splitlines()]
    text = "\n".join(line for line in lines if line)
    return _BLANKLINE_RE.sub("\n\n", text).strip()


def scrape_page(url: str, timeout_ms: int = 30_000) -> ScrapeResult:
    """Render ``url`` in headless Chromium and return cleaned page text.

    Raises:
        ScraperUnavailable: if Playwright or its browser binaries are missing.
    """
    try:
        from playwright.sync_api import sync_playwright  # deferred import
    except ImportError as exc:  # pragma: no cover - depends on environment
        raise ScraperUnavailable(
            "Playwright is not installed. Run:\n"
            "    pip install playwright\n"
            "    python -m playwright install chromium"
        ) from exc

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            page = browser.new_page(user_agent=(
                "Mozilla/5.0 (compatible; IntelDropBot/1.0; academic-research)"
            ))
            page.goto(url, wait_until="networkidle", timeout=timeout_ms)

            title = page.title()
            for selector in _NOISE_SELECTORS:
                page.eval_on_selector_all(
                    selector, "els => els.forEach(e => e.remove())"
                )
            body_text = page.inner_text("body")
            browser.close()
    except ScraperUnavailable:
        raise
    except Exception as exc:  # pragma: no cover - network/runtime dependent
        raise ScraperUnavailable(f"Failed to render {url}: {exc}") from exc

    return ScrapeResult(url=url, text=clean_text(body_text), title=title)
