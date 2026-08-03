# SEI-11 — Open questions

Status: ANSWERED — question 1 settled by the human, 2026-08-03.

**Verdict: (c), the `TrialBalance` object, with (d) as a sanctioned fallback.**
Recorded onto the implementation ticket SEI-9 (`Add a Ledger aggregate
enforcing double-entry across accounts`), which is where `trial_balance()` gets
built. Nothing further is owed on SEI-11.

## 1. What shape should `Ledger.trial_balance()` return?

**Unblocks:** SEI-11 itself, and every future caller of `Ledger` — this is an API
contract that later work builds against, so it is yours to decide, not mine.

To see it rather than read about it, on branch `research/trial-balance-shape`:

```bash
python -m ledger._prototype_trial_balance.tui
```

`a` posts the sample book, `1`/`2`/`3` switch shapes, `c` shows the caller code
each shape forces, `x` posts a deliberately unbalanced entry.

**Options**

- (a) `dict[str, Money]` — simplest to build and the best single-account lookup
  (`tb["Cash"]`). But it carries no debit/credit split, no account
  classification, and no totals, so every caller that *prints* a trial balance
  re-derives all three. Hardest to walk back later: callers index it directly,
  so changing your mind is a breaking change at every call site.
- (b) `list[TrialBalanceRow]` — ordered rows of (account, kind, debit, credit).
  Prints and exports directly. Single-account lookup degrades to an O(n) scan
  where the caller reassembles the signed balance by hand.
- (c) `TrialBalance` object with `.rows`, `.total_debits`, `.total_credits`,
  `.is_balanced`, `__getitem__` and `__str__` — ~55 lines of machinery, ~20 of
  it `__str__`. Every caller task collapses to one call.
- (d) Ship (b) now, add (c) later if the machinery earns its keep — (c) is a
  strict superset of (b), so this upgrade is additive, not breaking.

**Recommendation:** (c) — with (d) as an honest fallback if you want less code
on `main` today. Three things from the prototype drove it:

1. **Report ordering is a real trap, not a theoretical one.** Python dicts are
   insertion-ordered, so (a) does not "lose ordering" — it silently gives you
   *posting* order: `Cash, Owner's Equity, Equipment, Sales, Rent Expense, Bank
   Loan, Inventory, Accounts Payable`. That is a plausible-looking, wrong
   trial balance. Correct report order needs the account classification, which
   shape (a) does not carry at all.
2. **(c) recovers (a)'s only real advantage for six lines.** `__getitem__`
   makes `tb["Cash"]` work on the object too. So the lookup ergonomics that
   argue for a dict stop arguing for it.
3. **Only (c) makes an unbalanced book loud.** With the broken entry posted, all
   three *can* compute balance if the caller writes the check; only (c) prints
   `OUT OF BALANCE by 90.00 USD` without being asked. For a trial balance —
   whose entire job is catching that condition — a shape where the alarm is
   opt-in is the wrong default.

**Facts established:** Built all three against one shared 6-entry sample book;
implemented the same four caller tasks (report / lookup / balanced / export)
twelve times so the difference is caller code, not prose. Measured: the dict
export is 10 lines of JSON and carries no account kind; rows and object are
50 and 56 lines and do carry it. `Money` is already frozen, integer-minor-unit
and supports `+`/`-`, so all three shapes compose with it unchanged; no `Ledger`
exists yet, so there are no existing callers to break. `pytest -q` — 7 passed;
the prototype adds no tests and touches no production module.

**Answer:**
<!-- write below this line -->
C with D as honest fallback

---

**How this was read (agent, 2026-08-03).** Taken as: build (c), the
`TrialBalance` object, as the contract. (d) is not a second decision to make
later — it is permission to land shape (b)'s ordered rows first if the object's
machinery is not yet earning its keep, on the standing condition that the public
return type ends up as (c). Because (c) is a strict superset of (b), that path
is additive rather than breaking.

Binding on the implementer (SEI-9):

- `Ledger.trial_balance()` returns a `TrialBalance` object, not a `dict` and not
  a bare `list`.
- It carries `.rows` (ordered by account classification, **not** posting order),
  `.total_debits`, `.total_credits`, `.is_balanced`, `__getitem__`, `__str__`.
- `__str__` states the out-of-balance condition without being asked — that alarm
  is the point of the shape and must not become opt-in.
- Rows carry the account kind; posting order is never the report order.

Reference implementation to lift from: `src/ledger/_prototype_trial_balance/shapes.py`
on branch `research/trial-balance-shape` (`TrialBalance`, shape 3). That module is
pure and I/O-free precisely so it can be lifted largely as-is; `book.py` and
`tui.py` are throwaway scaffolding and stay on this branch.
