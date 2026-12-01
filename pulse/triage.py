"""Merge issues from every source into one ranked report."""
from __future__ import annotations

import json

from .sources import Issue

_SEV_ORDER = {"high": 0, "medium": 1, "low": 2}


def rank(issues: list[Issue]) -> list[Issue]:
    return sorted(issues, key=lambda i: (_SEV_ORDER.get(i.severity, 9), i.source))


def render_markdown(issues: list[Issue]) -> str:
    ranked = rank(issues)
    lines = ["# PipelinePulse — triage report", ""]

    if not ranked:
        lines.append("No issues found across dbt, BigQuery, and Airflow. ✅")
        return "\n".join(lines) + "\n"

    by_sev = {"high": [], "medium": [], "low": []}
    for i in ranked:
        by_sev.setdefault(i.severity, []).append(i)

    lines.append(f"**{len(ranked)} issue(s)** across "
                 f"{len({i.source for i in ranked})} source(s): "
                 f"{sum(1 for i in ranked if i.severity == 'high')} high, "
                 f"{sum(1 for i in ranked if i.severity == 'medium')} medium, "
                 f"{sum(1 for i in ranked if i.severity == 'low')} low.\n")

    for sev in ("high", "medium", "low"):
        if not by_sev[sev]:
            continue
        lines.append(f"## {sev.upper()}")
        for i in by_sev[sev]:
            lines.append(f"- **[{i.source}]** {i.title} — {i.detail}")
        lines.append("")

    return "\n".join(lines) + "\n"


def render_json(issues: list[Issue]) -> str:
    ranked = rank(issues)
    payload = {
        "issue_count": len(ranked),
        "high_count": sum(1 for i in ranked if i.severity == "high"),
        "medium_count": sum(1 for i in ranked if i.severity == "medium"),
        "low_count": sum(1 for i in ranked if i.severity == "low"),
        "issues": [
            {
                "source": i.source,
                "severity": i.severity,
                "title": i.title,
                "detail": i.detail,
            }
            for i in ranked
        ],
    }
    return json.dumps(payload, indent=2)
