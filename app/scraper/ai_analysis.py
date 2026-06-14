"""
AI-assisted semantic comparison of two page snapshots.

Owner: Mohammad Hamza Ahmed (Browser Automation & API Integration Engineer)

Given an "old" and "new" cleaned text snapshot, this module produces a short,
structured summary describing what changed -- price increases, features moved
behind premium tiers, plan restructuring, and so on.

It calls the Groq API (Llama models) when ``GROQ_API_KEY`` is configured. When
no key is present (offline development, CI, grading without credentials) it
falls back to a deterministic line-level diff summary, so the pipeline always
returns a usable result and the dashboard is never empty.
"""
from __future__ import annotations

import difflib
import json
import os
from dataclasses import dataclass

import requests

GROQ_ENDPOINT = "https://api.groq.com/openai/v1/chat/completions"
DEFAULT_MODEL = "llama-3.3-70b-versatile"

_SYSTEM_PROMPT = (
    "You are a competitive-intelligence analyst. You compare two text snapshots "
    "of a SaaS pricing/features page (an older and a newer capture) and report "
    "what changed commercially. Focus on price changes, plan/tier restructuring, "
    "features added or removed, and features moved between tiers. Ignore cosmetic "
    "wording changes. Respond ONLY with minified JSON of the form: "
    '{"has_changes": bool, "severity": "info|minor|major", "summary": "..."} '
    "Keep the summary under 80 words and factual."
)


@dataclass
class AnalysisResult:
    has_changes: bool
    severity: str       # info | minor | major
    summary: str
    used_ai: bool       # True if the Groq API produced this result


def _build_user_prompt(old_text: str, new_text: str, limit: int = 6000) -> str:
    return (
        "OLD SNAPSHOT:\n"
        f"{old_text[:limit]}\n\n"
        "NEW SNAPSHOT:\n"
        f"{new_text[:limit]}\n\n"
        "Compare the two snapshots and respond with the required JSON."
    )


def _diff_summary(old_text: str, new_text: str) -> AnalysisResult:
    """Deterministic fallback used when no Groq key is configured."""
    old_lines = old_text.splitlines()
    new_lines = new_text.splitlines()
    diff = list(difflib.unified_diff(old_lines, new_lines, lineterm=""))

    added = [ln[1:].strip() for ln in diff if ln.startswith("+") and not ln.startswith("+++")]
    removed = [ln[1:].strip() for ln in diff if ln.startswith("-") and not ln.startswith("---")]
    added = [ln for ln in added if ln]
    removed = [ln for ln in removed if ln]

    if not added and not removed:
        return AnalysisResult(False, "info", "No textual changes detected since the previous snapshot.", False)

    severity = "major" if (len(added) + len(removed)) > 12 else "minor"
    parts = [f"Detected {len(added)} added and {len(removed)} removed line(s)."]
    if added:
        parts.append("Added: " + "; ".join(added[:3]) + ("..." if len(added) > 3 else ""))
    if removed:
        parts.append("Removed: " + "; ".join(removed[:3]) + ("..." if len(removed) > 3 else ""))
    return AnalysisResult(True, severity, " ".join(parts), False)


def analyze_changes(old_text: str, new_text: str,
                    api_key: str | None = None,
                    model: str = DEFAULT_MODEL) -> AnalysisResult:
    """Summarise the difference between two snapshots.

    Uses Groq when an API key is available, otherwise a local diff summary.
    """
    api_key = api_key or os.environ.get("GROQ_API_KEY")
    if not api_key:
        return _diff_summary(old_text, new_text)

    payload = {
        "model": model,
        "temperature": 0.2,
        "response_format": {"type": "json_object"},
        "messages": [
            {"role": "system", "content": _SYSTEM_PROMPT},
            {"role": "user", "content": _build_user_prompt(old_text, new_text)},
        ],
    }
    headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}

    try:
        resp = requests.post(GROQ_ENDPOINT, json=payload, headers=headers, timeout=45)
        resp.raise_for_status()
        content = resp.json()["choices"][0]["message"]["content"]
        parsed = json.loads(content)
        return AnalysisResult(
            has_changes=bool(parsed.get("has_changes", False)),
            severity=str(parsed.get("severity", "info")),
            summary=str(parsed.get("summary", "")).strip() or "No summary returned.",
            used_ai=True,
        )
    except (requests.RequestException, KeyError, ValueError, json.JSONDecodeError):
        # Any API/parse failure degrades gracefully to the local diff summary.
        return _diff_summary(old_text, new_text)
