"""The LLM review pass.

``OpenAILLM`` sends the diff to any OpenAI-compatible model with a strict
review rubric and asks for findings as JSON lines. ``OfflineReviewer``
stands in when no key is set: it adds the judgement-style comments that
do not need a model (added error swallowing, bare excepts, long added
functions) using simple heuristics, and says plainly in its output that
it is the offline pass.
"""
from __future__ import annotations

import json
import os
import re
import urllib.request

from .rules import Finding

RUBRIC = """You are a senior code reviewer. Review this diff and report
ONLY real problems: bugs, security issues, broken edge cases, unclear
design. Do not comment on style or formatting.
Return a JSON array of objects: {"severity": "high|medium|low",
"file": "...", "line": <number or null>, "message": "..."}.
Return [] if the diff is clean.

DIFF:
{diff}"""


class OpenAILLM:
    name = "openai-compatible"

    def __init__(self):
        self.model = os.environ.get("CHAT_MODEL", "gpt-4o-mini")
        self.base = os.environ.get("LLM_BASE_URL", "https://api.openai.com/v1").rstrip("/")
        self.key = os.environ["LLM_API_KEY"]

    def review(self, diff_text: str) -> list[Finding]:
        body = json.dumps({"model": self.model, "temperature": 0, "messages": [
            {"role": "user", "content": RUBRIC.format(diff=diff_text[:12000])}]}).encode()
        req = urllib.request.Request(
            f"{self.base}/chat/completions", data=body, method="POST",
            headers={"Content-Type": "application/json",
                     "Authorization": f"Bearer {self.key}"})
        with urllib.request.urlopen(req, timeout=90) as resp:
            content = json.loads(resp.read())["choices"][0]["message"]["content"]
        match = re.search(r"\[.*\]", content, re.S)
        if not match:
            return []
        return [Finding(f.get("severity", "low"), f.get("file", "?"), f.get("line"),
                        f.get("message", ""), source="llm")
                for f in json.loads(match.group(0))]


class OfflineReviewer:
    name = "offline-heuristics"

    def review(self, diff_text: str) -> list[Finding]:
        findings = []
        from .rules import parse_diff
        for path, lines in parse_diff(diff_text).items():
            run = 0  # length of the current added function body, roughly
            for lineno, text in lines:
                if re.search(r"^\+\s*except\s*:", text) or "except Exception: pass" in text:
                    findings.append(Finding("high", path, lineno,
                        "bare/swallowed exception - failures will be invisible", source="llm"))
                if re.search(r"^\+\s*(def |function |const \w+ = \(|async )", text):
                    run = 0
                else:
                    run += 1
                    if run == 60:
                        findings.append(Finding("medium", path, lineno,
                            "long added function (60+ lines) - check it does one thing", source="llm"))
        return findings


def default_reviewer():
    return OpenAILLM() if os.environ.get("LLM_API_KEY") else OfflineReviewer()
