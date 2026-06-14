"""
Playwright-based browser scraper.

Owner: Mohammad Hamza Ahmed (Browser Automation & API Integration Engineer)

Loads a SaaS pricing page in a headless Chromium browser, waits for the page
to settle, and extracts clean, human-readable text. Using a real browser lets
us handle JavaScript-rendered pricing tables that a plain ``requests`` fetch
would miss.

This module scrapes *responsibly*:
  * It checks the target site's ``robots.txt`` before loading a page and
    refuses to scrape paths the site has disallowed.
  * It retries a failed load a couple of times with a short backoff, so a
    single slow response doesn't fail the whole audit.

The Playwright import is deferred so the rest of the application (database,
routes, tests) can run in environments where browsers are not installed. If
Playwright is unavailable, :func:`scrape_page` raises ``ScraperUnavailable``
with an actionable message instead of crashing at import time.
"""
from __future__ import annotations

import re
import time
import urllib.robotparser
from dataclasses import dataclass
from urllib.parse import urlparse

# Identifies our bot to websites. The token before the slash is what we match
# against robots.txt rules.
USER_AGENT = "Mozilla/5.0 (compatible; IntelDropBot/1.0; academic-research)"
ROBOTS_AGENT = "IntelDropBot"


class ScraperUnavailable(RuntimeError):
    """Raised when Playwright / its browsers are not installed, or a page can't be scraped."""


class ScrapingNotAllowed(ScraperUnavailable):
    """Raised when a site's robots.txt disallows scraping the requested URL."""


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


def is_allowed_by_robots(url: str) -> bool:
    """Return True if the site's robots.txt permits scraping ``url``.

    Looks up ``<scheme>://<host>/robots.txt`` and asks whether our user agent
    may fetch the path. If robots.txt can't be reached (missing, network
    hiccup), we default to allowing the fetch -- the common, polite default.
    """
    parsed = urlparse(url)
    if not parsed.scheme or not parsed.netloc:
        return False
    robots_url = f"{parsed.scheme}://{parsed.netloc}/robots.txt"

    parser = urllib.robotparser.RobotFileParser()
    parser.set_url(robots_url)
    try:
        parser.read()
    except Exception:
        # No reachable robots.txt -> assume allowed.
        return True
    return parser.can_fetch(ROBOTS_AGENT, url)


def scrape_page(url: str, timeout_ms: int = 30_000, retries: int = 2,
                respect_robots: bool = True) -> ScrapeResult:
    """Render ``url`` in headless Chromium and return cleaned page text.

    Args:
        url: the page to scrape.
        timeout_ms: per-attempt navigation timeout.
        retries: how many extra attempts to make if a load fails (so a value
            of 2 means up to 3 attempts total).
        respect_robots: when True, refuse URLs disallowed by robots.txt.

    Raises:
        ScrapingNotAllowed: if robots.txt disallows the URL.
        ScraperUnavailable: if Playwright is missing or every attempt fails.
    """
    if respect_robots and not is_allowed_by_robots(url):
        raise ScrapingNotAllowed(
            f"This site's robots.txt disallows scraping {url}. Skipping out of respect for the site's rules."
        )

    try:
        from playwright.sync_api import sync_playwright  # deferred import
    except ImportError as exc:  # pragma: no cover - depends on environment
        raise ScraperUnavailable(
            "Playwright is not installed. Run:\n"
            "    pip install playwright\n"
            "    python -m playwright install chromium"
        ) from exc

    last_error: Exception | None = None
    for attempt in range(retries + 1):
        try:
            with sync_playwright() as p:
                browser = p.chromium.launch(headless=True)
                page = browser.new_page(user_agent=USER_AGENT)
                page.goto(url, wait_until="networkidle", timeout=timeout_ms)

                title = page.title()
                for selector in _NOISE_SELECTORS:
                    page.eval_on_selector_all(
                        selector, "els => els.forEach(e => e.remove())"
                    )
                body_text = page.inner_text("body")
                browser.close()
            return ScrapeResult(url=url, text=clean_text(body_text), title=title)
        except Exception as exc:  # pragma: no cover - network/runtime dependent
            last_error = exc
            if attempt < retries:
                # Short, increasing backoff before the next try (1.5s, 3s, ...).
                time.sleep(1.5 * (attempt + 1))

    raise ScraperUnavailable(
        f"Failed to render {url} after {retries + 1} attempt(s): {last_error}"
    )