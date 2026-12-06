"""CLI:
    git diff HEAD | python main.py -
    python main.py samples/sample.diff
"""
import sys

from reviewer.llm import default_reviewer
from reviewer.report import format_report, review_diff

if __name__ == "__main__":
    source = sys.argv[1] if len(sys.argv) > 1 else "samples/sample.diff"
    diff_text = sys.stdin.read() if source == "-" else open(source).read()
    reviewer = default_reviewer()
    findings = review_diff(diff_text, reviewer)
    print(format_report(findings, reviewer.name))
