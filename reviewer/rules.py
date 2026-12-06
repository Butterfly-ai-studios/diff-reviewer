"""Deterministic rule checks that run on every diff, free and instant.

An LLM reviewer is inconsistent and costs money per run. These checks
are neither: they catch the mechanical problems (secrets, debug prints,
oversized files, missing tests) on every single diff, so the model's
attention is spent on design and logic instead.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

SECRET_PATTERNS = [
    (re.compile(r"(?i)(api[_-]?key|secret|password|token)\s*[:=]\s*['\"][^'\"]{8,}['\"]"), "possible hard-coded secret"),
    (re.compile(r"AKIA[0-9A-Z]{16}"), "possible AWS access key"),
    (re.compile(r"-----BEGIN (RSA |EC )?PRIVATE KEY-----"), "private key material"),
]
DEBUG_PATTERNS = [
    (re.compile(r"^\+\s*print\("), "debug print left in code"),
    (re.compile(r"^\+\s*console\.log\("), "console.log left in code"),
    (re.compile(r"^\+\s*debugger;?"), "debugger statement left in code"),
]
MAX_FILE_LINES = 400


@dataclass
class Finding:
    severity: str   # "high" | "medium" | "low"
    file: str
    line: int | None
    message: str
    source: str = "rules"


def parse_diff(diff_text: str) -> dict[str, list[tuple[int, str]]]:
    """Return {file: [(new_line_number, added_line_text), ...]} for + lines."""
    files: dict[str, list[tuple[int, str]]] = {}
    current: str | None = None
    new_line = 0
    for raw in diff_text.splitlines():
        if raw.startswith("+++ b/"):
            current = raw[6:]
            files.setdefault(current, [])
        elif raw.startswith("@@"):
            m = re.search(r"\+(\d+)", raw)
            new_line = int(m.group(1)) if m else 0
        elif current is not None:
            if raw.startswith("+") and not raw.startswith("+++"):
                files[current].append((new_line, raw))
                new_line += 1
            elif raw.startswith("-"):
                pass
            else:
                new_line += 1
    return files


def check_diff(diff_text: str) -> list[Finding]:
    findings: list[Finding] = []
    parsed = parse_diff(diff_text)
    changed_tests = any("test" in path.lower() for path in parsed)
    for path, lines in parsed.items():
        if len(lines) > MAX_FILE_LINES:
            findings.append(Finding("medium", path, None,
                                    f"{len(lines)} added lines in one file - consider splitting the change"))
        for lineno, text in lines:
            for pattern, message in SECRET_PATTERNS:
                if pattern.search(text):
                    findings.append(Finding("high", path, lineno, message))
            for pattern, message in DEBUG_PATTERNS:
                if pattern.search(text):
                    findings.append(Finding("low", path, lineno, message))
            if "TODO" in text or "FIXME" in text:
                findings.append(Finding("low", path, lineno, "TODO/FIXME added - track it or remove it"))
        if (path.endswith((".py", ".ts", ".js")) and "test" not in path.lower()
                and len(lines) >= 30 and not changed_tests):
            findings.append(Finding("medium", path, None,
                                    "code changed by 30+ lines with no test changes in this diff"))
    return findings
