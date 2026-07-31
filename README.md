# symphony-sandbox

Throwaway repo for exercising [symphony-cc](https://github.com/teterouge/symphony-cc)
agent orchestration. The code here exists to give agents something real to read, edit,
test, and open PRs against. Nothing in it is precious.

## What's here

A tiny ledger library — deliberately imperfect, so there are honest tickets to file
against it: missing docstrings, an untested branch, a `TODO`, no input validation.

```
src/ledger/       the library
tests/            pytest suite
```

## Running

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
pytest -q
```

## Rules for agents

- Work on a feature branch. Never push to `main`; it's protected.
- Open a PR and move the Linear issue to `In Review`. A human merges.
