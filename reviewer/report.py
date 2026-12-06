"""Merge rule + LLM findings into one readable report."""
from __future__ import annotations

from .llm import default_reviewer
from .rules import Finding, check_diff

SEVERITY_ORDER = {"high": 0, "medium": 1, "low": 2}


def review_diff(diff_text: str, reviewer=None) -> list[Finding]:
    reviewer = reviewer or default_reviewer()
    findings = check_diff(diff_text) + reviewer.review(diff_text)
    findings.sort(key=lambda f: (SEVERITY_ORDER.get(f.severity, 3), f.file))
    return findings


def format_report(findings: list[Finding], reviewer_name: str) -> str:
    lines = [f"# Diff review ({len(findings)} findings, passes: rules + {reviewer_name})", ""]
    if not findings:
        lines.append("No findings. The diff looks clean to both passes.")
    for f in findings:
        where = f"{f.file}:{f.line}" if f.line else f.file
        lines.append(f"- **{f.severity.upper()}** `{where}` ({f.source}) - {f.message}")
    return "\n".join(lines)
