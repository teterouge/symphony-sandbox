# SEI-9 / phase 1 / subphase 1 — Ledger aggregate

Policy: `general` @ `sha256:7c190b52cf7ed585`. Single phase, single subphase — this ticket is
one deliverable on an existing codebase, so PHASE_SPLIT and SUBPHASE_SPLIT are one-item states
and the SPEC / BUILD_PLAN / PROOF_OBLIGATION artifacts are consolidated here.

## DETECT — convention verdict: ADOPT

The target is in-flight, not greenfield. The existing cohort is internally consistent:

| axis | adopted convention | evidence |
|---|---|---|
| language | Python ≥3.11, `from __future__ import annotations` | `pyproject.toml`, both modules |
| layout | `src/` layout, package `src/ledger/` | `pyproject.toml` `where = ["src"]` |
| module naming | one lowercase noun per module (`money.py`, `account.py`) | existing files |
| public surface | re-exported from `src/ledger/__init__.py` via `__all__` | `__init__.py` |
| value objects | `@dataclass(frozen=True)` | `Money` |
| errors | named exception classes, docstring records the ADR | `InvalidAmount`, `InsufficientFunds` |
| money | integer minor units, never floats | `CLAUDE.md`, `Money.cents` |
| tests | `tests/test_<module>.py`, plain `assert`, `pytest.raises` | `test_money.py`, `test_account.py` |
| decisions | `docs/decisions/NNNN-slug.md` | ADRs 0001, 0002 |
| validation | `pytest -q` | `CLAUDE.md` |

No forked axis. Confidence high on every axis → ADOPT, no confirm needed.

## ORIENT — prior work this subphase must honour

Locked and binding, not re-openable here:

1. **ADR 0001** — an amount is a strictly positive magnitude; direction is carried by the
   operation, never by the sign. `InvalidAmount(ValueError)` is the rejection.
2. **ADR 0002** — `trial_balance()` returns a `TrialBalance` object. Required surface:
   `.rows` (ordered by classification), `.total_debits`, `.total_credits`, `.is_balanced`,
   `__getitem__`, `__str__` that states out-of-balance unprompted. Rows carry the account kind.
3. **CONTEXT.md** — a **Posting** either succeeds completely or does not happen at all;
   **History** is append-only; **Reversal**, not negative amounts, undoes a posting.
4. **AC4** — existing `Account` and `Money` behaviour is unchanged.

Reference implementation to lift: `_prototype_trial_balance/shapes.py` @
`research/trial-balance-shape` `5549925` (never merged). `book.py` / `tui.py` stay there.

## SPEC

### Design decision 1 — how postings are represented

The ticket calls this out as the decision to make. **Chosen:** an entry is a memo plus two or
more unsigned, directed postings.

```
Direction    = DEBIT | CREDIT                    (enum)
Posting      = (account: str, direction: Direction, amount: Money)
JournalEntry = (memo: str, postings: tuple[Posting, ...])
```

`amount` is always strictly positive; direction lives in `Posting.direction`. Rejected:
signed amounts (`+100` debit / `-100` credit), which is exactly the "sign as a parallel way to
express direction" failure mode ADR 0001 and ADR 0002 both exist to prevent.

An entry balances when `sum(debits) == sum(credits)`. This is the only balance rule; it is
checked on the entry as a whole, never per-posting.

### Design decision 2 — where the account kind comes from

ADR 0002 flags this as a real prerequisite and explicitly delegates it here ("where the kind
actually comes from is yours to settle"). The prototype's static `ACCOUNT_KINDS` module map is
scaffolding and is **not** carried over.

**Chosen:** the kind is supplied when the account is opened, and the `Ledger` owns it —
`ledger.open_account("Cash", AccountKind.ASSET)`.

Reasoning: classification is a *chart-of-accounts* fact, i.e. a property of an account's role
within one ledger, not an intrinsic property of a standalone account. Putting it on the
`Ledger` keeps AC4 literally true — `Account` is not touched at all — and makes the kind
mandatory at open time, so `trial_balance()` can never fall back to an "unclassified" bucket
or to the prototype's silent `.get(account, "expense")` default. `AccountKind` is an enum, so
a typo is rejected at `open_account` rather than silently mis-sorting the report.

### Design decision 3 — `Ledger` does not store `Account` instances

`Account` enforces a non-negative balance via `InsufficientFunds`. That invariant is correct
for a deposit account and **wrong** for a ledger account: crediting `Owner's Equity` by
$10,000 is a normal, required double-entry operation that `Account.withdraw` would refuse
from a zero balance. Reusing `Account` would therefore force one of two unacceptable moves —
relax `InsufficientFunds` (breaks AC4) or make equity/liability/income accounts unpostable.

Worse, `Account.withdraw` raising mid-apply would leave earlier postings of the same entry
already committed — a partial state, which AC2 forbids outright.

So `Ledger` holds its own `LedgerAccount` records (name, kind, currency, signed balance,
append-only history). `Money` is reused unchanged. `Account` is untouched and un-imported.

### Design decision 4 — atomicity

`Ledger.post()` validates the **entire** entry before mutating anything, in this order:

1. at least two postings
2. every amount strictly positive → `InvalidAmount`
3. every named account already open → `UnknownAccount`
4. every currency matches the ledger currency → `ValueError`
5. total debits == total credits → `UnbalancedEntry`

Only after all five pass does it apply the postings. No check can fail after the first
mutation, so a rejected entry provably leaves no partial state.

### Public surface

`src/ledger/ledger.py` — `Ledger`, `LedgerAccount`, `AccountKind`, `Direction`, `Posting`,
`JournalEntry`, `UnbalancedEntry`, `UnknownAccount`, `DuplicateAccount`
`src/ledger/trial_balance.py` — `TrialBalance`, `TrialBalanceRow`
Both re-exported from `src/ledger/__init__.py`, appended to `__all__`.

### Report order

`AccountKind` is declared in report order — asset, liability, equity, income, expense — and
rows sort by `(kind_order, account_name)`. Derived from the enum's own declaration order, so
the ordering cannot drift from the enum.

### Normal balance / sign convention

Internally each `LedgerAccount` carries a signed balance in cents where **positive is a debit
balance**, matching the prototype. `TrialBalanceRow` splits that into separate `debit` and
`credit` `Money` fields (never a sign). `TrialBalance.__getitem__` returns the signed
convenience value, which ADR 0002 explicitly sanctions for lookup.

## BUILD_PLAN

| # | step | file | depends on |
|---|---|---|---|
| 1 | `AccountKind`, `Direction` enums | `ledger.py` | — |
| 2 | `Posting`, `JournalEntry` frozen dataclasses | `ledger.py` | 1 |
| 3 | `UnbalancedEntry`, `UnknownAccount`, `DuplicateAccount` | `ledger.py` | — |
| 4 | `TrialBalanceRow`, `TrialBalance` lifted from `shapes.py` | `trial_balance.py` | — |
| 5 | `LedgerAccount` | `ledger.py` | 1 |
| 6 | `Ledger.open_account` / `.post` / `.trial_balance` / `.accounts` | `ledger.py` | 1-5 |
| 7 | re-export | `__init__.py` | 6 |
| 8 | tests | `tests/test_ledger.py`, `tests/test_trial_balance.py` | 7 |

`trial_balance.py` must not import `ledger.py` (the dependency runs one way only, so the
report type stays as pure and liftable as the prototype's was).

## PROOF_OBLIGATION — every AC expanded into a checkable proof

A claim with no proof is a tripwire, not a pass. Each obligation names the test that
discharges it.

| # | acceptance criterion | proof obligation | discharging test |
|---|---|---|---|
| PO-1 | opens named accounts, posts balanced entries | open 2+ accounts, post a balanced entry, assert both balances moved by the posted amounts and history recorded | `test_post_balanced_entry_moves_both_balances` |
| PO-2 | unbalanced posting rejected, **no partial state** | snapshot every balance **and** every history *before*; post an entry whose first posting alone would succeed; assert `UnbalancedEntry` **and** that the full snapshot is byte-identical after | `test_unbalanced_entry_leaves_no_partial_state` |
| PO-3 | `trial_balance()` per-account balances sum to zero | assert `sum(debit - credit) == 0` across rows, and `total_debits == total_credits`, and `is_balanced` | `test_trial_balance_sums_to_zero` |
| PO-4 | `Account` / `Money` unchanged | existing 22 tests pass untouched; assert `ledger.py` never imports `account` | `test_ledger_does_not_touch_account` + full suite |
| PO-5 | ADR 0002 return type | `isinstance(ledger.trial_balance(), TrialBalance)`; assert all six surface members exist and behave | `test_trial_balance_returns_object_with_required_surface` |
| PO-6 | rows ordered by classification, **never** posting order | build a ledger whose posting order deliberately differs from report order; assert row order is asset→liability→equity→income→expense and **assert it differs from posting order** | `test_report_order_is_classification_not_posting_order` |
| PO-7 | `__str__` states out-of-balance unprompted | force an out-of-balance trial balance without going through `post()`; assert `"OUT OF BALANCE"` in `str(tb)` **without the caller asking**; and assert it is absent when balanced | `test_str_announces_out_of_balance_unprompted` |
| PO-8 | ADR 0001 upheld at the ledger boundary | zero and negative amounts rejected with `InvalidAmount`, no state change | `test_non_positive_amount_rejected` |

PO-2, PO-6 and PO-7 are the three the ADR and the ticket both flag as easy to get silently
wrong. Each is written as a **differential** assertion (before vs after, report vs posting
order, balanced vs not) rather than a spot check, because a spot check passes vacuously on all
three.

## Validation

Tier 2 (subphase) → tier 5 at terminal, per policy. Command: `pytest -q`, executed in the
workspace and captured. Self-reported green does not count.
