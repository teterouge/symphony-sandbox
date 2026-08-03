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
CONTEXT.md        the domain glossary -- what the words mean
docs/decisions/   architecture decision records -- why things are the way they are
```

Before changing how money behaves, read `CONTEXT.md` and the relevant ADR. The one that
binds most of the library today is
[0001 — non-positive amounts](docs/decisions/0001-non-positive-amounts.md): **amounts are
always strictly positive; direction is carried by the operation, never by the sign.**

## Running

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
pytest -q
```

## Rules for agents

- Work on a feature branch. Never push to `main`; it's protected.
- Open a PR and move the Linear issue to `In Review`. A human merges.
