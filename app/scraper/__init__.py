"""Scraping & external-API package for IntelDrop (owner: Mohammad Hamza Ahmed)."""
from .ai_analysis import AnalysisResult, analyze_changes
from .browser_scraper import (
    ScrapeResult,
    ScraperUnavailable,
    ScrapingNotAllowed,
    is_allowed_by_robots,
    scrape_page,
)
from .wayback import ArchivedSnapshot, WaybackError, fetch_archived_text

__all__ = [
    "scrape_page", "ScrapeResult", "ScraperUnavailable", "ScrapingNotAllowed",
    "is_allowed_by_robots",
    "fetch_archived_text", "ArchivedSnapshot", "WaybackError",
    "analyze_changes", "AnalysisResult",
]