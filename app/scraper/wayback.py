"""
Internet Archive Wayback Machine integration.

Owner: Mohammad Hamza Ahmed (Browser Automation & API Integration Engineer)

Provides two capabilities:

  * :func:`closest_snapshot` -- ask the Wayback "available" API for the
    archived capture closest to a given timestamp.
  * :func:`fetch_archived_text` -- download an archived capture and reduce it
    to clean text so it can be compared against a live snapshot.

All network calls go through ``requests`` with explicit timeouts and a single
retry, so a transient archive outage does not take the whole audit down.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

import requests

AVAILABLE_API = "https://archive.org/wayback/available"
_TAG_RE = re.compile(r"<[^>]+>")
_WS_RE = re.compile(r"\s+")


class WaybackError(RuntimeError):
    """Raised when the Wayback Machine cannot satisfy a request."""


@dataclass
class ArchivedSnapshot:
    url: str
    timestamp: str   # YYYYMMDDhhmmss as returned by the API


def _get(url: str, *, params: dict | None = None, timeout: int = 20) -> requests.Response:
    last_exc: Exception | None = None
    for _ in range(2):  # one retry
        try:
            resp = requests.get(url, params=params, timeout=timeout)
            resp.raise_for_status()
            return resp
        except requests.RequestException as exc:  # pragma: no cover - network dependent
            last_exc = exc
    raise WaybackError(f"Wayback request failed: {last_exc}")


def closest_snapshot(url: str, timestamp: str = "") -> ArchivedSnapshot | None:
    """Return the archived capture closest to ``timestamp`` (YYYYMMDD), or None.

    An empty timestamp asks for the most recent capture.
    """
    params = {"url": url}
    if timestamp:
        params["timestamp"] = timestamp

    data = _get(AVAILABLE_API, params=params).json()
    closest = data.get("archived_snapshots", {}).get("closest")
    if not closest or not closest.get("available"):
        return None
    return ArchivedSnapshot(url=closest["url"], timestamp=closest.get("timestamp", ""))


def _html_to_text(html: str) -> str:
    text = _TAG_RE.sub(" ", html)
    return _WS_RE.sub(" ", text).strip()


def fetch_archived_text(url: str, timestamp: str = "") -> tuple[str, str]:
    """Fetch the archived capture closest to ``timestamp``.

    Returns a ``(text, archive_url)`` tuple. Raises :class:`WaybackError` when
    no capture exists for the URL.
    """
    snapshot = closest_snapshot(url, timestamp)
    if snapshot is None:
        raise WaybackError(f"No archived capture found for {url}")

    html = _get(snapshot.url, timeout=30).text
    return _html_to_text(html), snapshot.url
