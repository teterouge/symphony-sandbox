# PROTOTYPE — throwaway. Do not merge to `main`.

Lives on branch `research/trial-balance-shape`. Nothing here is production code:
no tests, no error handling, no abstractions. It exists to answer one question
and then be thrown away.

## The question

`Ledger.trial_balance()` does not exist yet. Before it is built we have to
settle **what it hands back**, because every caller in the codebase will be
written against that shape and the shape is hard to argue about on paper.
Three candidates:

1. `dict[str, Money]` — account name to signed balance. Simple, loses report
   ordering and per-account metadata.
2. `list[TrialBalanceRow]` — ordered rows of (account, debit, credit). Verbose,
   but prints like a real trial balance.
3. A `TrialBalance` object with `.rows`, `.total_debits`, `.total_credits` and
   `__str__`. Richest, most machinery to build and maintain.

This prototype builds **all three over one shared sample book** and then makes
each of them answer the same four questions a real caller will ask:

- **report** — print a trial balance
- **lookup** — what is the balance of one named account?
- **balanced** — does the book balance?
- **export** — serialise it for an API response or a CSV

The interesting output is not the three return values. It is the **caller code
each shape forces you to write** — press `c` in the TUI to see it side by side
with the result.

## Run it

```bash
python -m ledger._prototype_trial_balance.tui
```

(from the repo root, with the package installed — `pip install -e .` — or with
`PYTHONPATH=src`.)

Keys are listed at the bottom of every frame. The ones that matter:

- `1` `2` `3` — switch between the three candidate shapes
- `j` — post the next journal entry from the sample book
- `x` — post a **deliberately unbalanced** entry (this is where the shapes
  stop being equivalent)
- `c` — toggle the caller-code view
- `a` — post every remaining sample entry at once
- `r` — reset, `q` — quit

## What lives where

- `book.py` — the in-memory posting log and the sample data. Not the real
  `Ledger`; just enough of one to have something to take a trial balance of.
- `shapes.py` — **the part worth keeping.** Pure, no I/O. The three candidate
  return shapes and the four caller tasks implemented against each.
- `tui.py` — the throwaway shell. Thin. Imports `shapes`, never the reverse.

## The verdict

Not mine to give. See `docs/questions/SEI-11.md` on this branch for the
question as it was put to the human, my recommendation, and the reasoning.
