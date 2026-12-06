![AI Code Reviewer](banner.png)

# diff-reviewer

**Code review in two passes: deterministic rules catch the mechanical problems on every diff, then an LLM pass spends its attention on design and logic.**

![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)
![Python](https://img.shields.io/badge/Python-3.10%2B-blue.svg)
![Dependencies](https://img.shields.io/badge/dependencies-none-brightgreen.svg)

LLM-only review is inconsistent and costs money per run; rules-only review
misses judgement calls. This project runs both, in that order: a rules pass
(secrets, debug prints, private keys, oversized files, code changed with no
test changes) that is free, instant and identical every time — then a model
pass with a strict rubric ("real problems only, no style comments") whose
findings merge into one severity-sorted report. With no API key, an offline
heuristic pass stands in and labels itself honestly in the report header.

## What it does

- Parses unified diffs and tracks exact new-file line numbers for findings
- Rules pass: hard-coded secrets, AWS keys, private keys, `print`/`console.log`/`debugger`, TODOs, 400+ line files, untested changes
- LLM pass: bug/design-focused rubric, findings returned as structured JSON
- One merged report, sorted by severity, each finding tagged with its source pass

## Demo

```console
$ python main.py samples/sample.diff
# Diff review (3 findings, passes: rules + offline-heuristics)

- **HIGH** `app/payments.py:12` (rules) - possible hard-coded secret
- **HIGH** `app/payments.py:15` (llm) - bare/swallowed exception - failures will be invisible
- **LOW** `app/payments.py:16` (rules) - debug print left in code
```

## Architecture

```mermaid
flowchart LR
    A[git diff] --> B[Parser<br/>files + line numbers]
    B --> C[Rules pass<br/>secrets · debug · size · tests]
    B --> D[LLM pass<br/>strict rubric → JSON findings]
    C --> E[Merged report<br/>severity-sorted]
    D --> E
```

## Quick start

```bash
git clone https://github.com/Butterfly-ai-studios/diff-reviewer.git
cd diff-reviewer
python main.py samples/sample.diff
git diff HEAD | python main.py -     # review your own working tree
python -m unittest discover -s tests
```

With `LLM_API_KEY` set (see `.env.example`), the second pass is a real
OpenAI-compatible model instead of the offline heuristics.

## Configuration

| Variable | Default | Purpose |
|---|---|---|
| `LLM_API_KEY` | *(empty = offline pass)* | Enables the real model review |
| `LLM_BASE_URL` | `https://api.openai.com/v1` | Any OpenAI-compatible endpoint |
| `CHAT_MODEL` | `gpt-4o-mini` | Chat model |

## How this maps to a production system

Review is a step in my own build pipeline (plan → build → review → check
vulnerabilities → test → ship), and this is that step, productised.
Production adds:

- **CI integration** — runs on every pull request, posts findings as inline PR comments, fails the build on HIGH
- **Repo-specific rules** — the rules file becomes per-project configuration
- **Deduplication memory** — findings a human marked "accepted" stop reappearing
- **The rules first, always** — the model never spends tokens rediscovering a leaked key a regex finds for free

## Project structure

```
reviewer/
  rules.py   diff parser + deterministic checks
  llm.py     OpenAI-compatible reviewer (JSON rubric) + offline heuristics
  report.py  merge, sort, format
main.py      CLI: file path or stdin
samples/     a diff with planted problems
tests/       parser, rules and full-review tests
```

## License

MIT — see [LICENSE](LICENSE).

---
Built by [Masud Hossen](https://github.com/Butterfly-ai-studios) — AI product builder (VOOQIO, Foundqio). Part of a 10-project AI engineering portfolio.
