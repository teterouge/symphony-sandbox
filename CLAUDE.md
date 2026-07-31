# symphony-sandbox

Throwaway repo used to exercise agent orchestration. Small on purpose.

## Conventions

- Python 3.11+, `src/` layout, type hints on new code.
- Money is always integer minor units. Never floats.
- Every behaviour change needs a test in `tests/`.

## Validation

Run before every push:

```bash
pytest -q
```

## Branch policy

Feature branches only. `main` is protected: agents open PRs, humans merge.
