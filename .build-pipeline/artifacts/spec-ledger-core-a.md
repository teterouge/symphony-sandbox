# SPEC — SEI-9 / phase `ledger-core` / subphase `a`

**Ticket:** SEI-9 — add a `Ledger` aggregate enforcing double-entry across accounts
**Target:** branch at `daaec1c`, base `5c28f22`
**Binding decisions:** ADR 0001, ADR 0002 — both ACCEPTED, neither re-openable here.

This subphase is **the whole of SEI-9**. The `Ledger`/`TrialBalance` implementation already exists at HEAD (`daaec1c`); the work is to *verify* it against the four acceptance criteria and ADR 0002's binding surface, discharge the two carried obligations (CONTEXT.md fold-in, dangling docstring reference), and confirm the suite is green. Where verification finds the code already conformant, the correct outcome is **no change** — not a rewrite.

## Scope

### In scope
- Verification of `src/ledger/ledger.py` and `src/ledger/trial_balance.py` against AC1–AC4 and ADR 0002's required surface, including both load-bearing constraints.
- Verification of `tests/test_ledger.py` and `tests/test_trial_balance.py` against the issue's non-negotiable validation list.
- Folding ADR 0002's four domain terms into `CONTEXT.md`.
- Correcting the dangling path in `src/ledger/ledger.py`'s module docstring.
- Running `pytest -q` to green.
- Remediation of any gap the verification finds, minimally and in place.

## Requirements

`[VERIFY]` = expected already satisfied at HEAD; confirm and record. `[CHANGE]` = a known-unmet obligation that must be discharged.

### Domain behaviour

**R1 `[VERIFY]` — Named accounts and balanced postings.** `Ledger` exposes `open_account(name, kind)` and `post(memo, postings)` accepting an entry of two or more postings whose total debits equal total credits, applying each posting to its named account. *Source:* AC1.

**R2 `[VERIFY]` — Atomic rejection.** `post()` validates the entire entry — posting count >= 2, every amount strictly positive, every named account open, every currency matching — **before** mutating any account. A rejected entry leaves every balance and history identical. *Source:* AC2; CONTEXT.md → Posting; ADR 0001 Consequences.

**R3 `[VERIFY]` — Trial balance sums to zero.** `Ledger.trial_balance()` returns per-account balances whose signed sum is exactly zero, and whose `total_debits` equal `total_credits`. *Source:* AC3.

**R4 `[VERIFY]` — `Account` and `Money` untouched.** `account.py`, `money.py`, `test_account.py`, `test_money.py` byte-identical to base `5c28f22`. `ledger.py` imports **only** `InvalidAmount` from `.account` — never the `Account` class, whose `InsufficientFunds` guard would wrongly refuse a normal credit to an equity or liability account. *Source:* AC4.

### ADR 0002 — binding return shape

**R5 `[VERIFY]` — `TrialBalance` object, full surface.** `trial_balance()` returns a `TrialBalance` — not `dict[str, Money]`, not a bare `list[TrialBalanceRow]` — carrying `.rows`, `.total_debits` (`Money`), `.total_credits` (`Money`), `.is_balanced` (`bool`), `__getitem__` (name → signed `Money`), `__str__`. Each row carries account name, kind, debit and credit in **separate fields**. *Source:* ADR 0002 Decision / Required surface.

**R6 `[VERIFY]` — Report order is classification order (load-bearing).** `.rows` ordered by classification (asset, liability, equity, income, expense), **never** posting or insertion order. Ties within a kind resolve by account name, deterministically. *Source:* ADR 0002 "rows are ordered by classification, never by posting order".

**R7 `[VERIFY]` — `__str__` announces out-of-balance unprompted (load-bearing).** `str(tb)` states the out-of-balance condition without the caller asking, and says nothing when the book balances. *Source:* ADR 0002 Decision.

**R8 `[VERIFY]` — Account kind is owned by `Ledger`.** Classification supplied at `open_account` and owned by `Ledger`, not `Account`. A non-`AccountKind` value refused at `open_account`, not deferred to `trial_balance()`. The prototype's static `ACCOUNT_KINDS` map is **not** carried over. *Source:* ADR 0002 Consequences ("This is a real prerequisite, not a detail").

**R9 `[VERIFY]` — Lifted module stays pure.** `trial_balance.py` is pure and I/O-free and does **not** import `ledger.py`; `book.py`, `tui.py`, comparison functions and `report_sort_key` are not carried over. *Source:* ADR 0002.

### ADR 0001 — unsigned amounts, direction by operation

**R10 `[VERIFY]` — Positive amounts enforced at the ledger boundary.** Every posting amount validated `cents > 0`, else `InvalidAmount`, with no state change. Validation covers **every** posting, not just the first. *Source:* ADR 0001.

**R11 `[VERIFY]` — No signed amount as a parallel expression of direction.** Direction carried by `Posting.direction` (a `Direction` enum), never by sign. Signed values appear only where ADR 0001 permits them as a *reporting* concern: `LedgerAccount`'s internal signed balance and `TrialBalance.__getitem__`'s signed return. `TrialBalanceRow` keeps debit and credit separate. *Source:* ADR 0001 "Do not reintroduce signed amounts as a second, parallel way to express direction".

### Carried obligations

**R12 `[CHANGE]` — Fold ADR 0002's four domain terms into `CONTEXT.md`.** `CONTEXT.md` gains **Trial balance**, **Account kind / classification**, **Report order**, **Out of balance**, faithful to ADR 0002's Domain terms section, in CONTEXT.md's existing definition-list format (`**Term**` on its own line, `: definition` next), under a new `## Trial balance` heading placed after `## Accounts`. At least one carries a link to `docs/decisions/0002-trial-balance-return-shape.md`, mirroring how **Amount** cites ADR 0001. The two load-bearing clauses survive the fold: **Report order** states it is "never the order postings happened to arrive in"; **Out of balance** states that reporting it is "never opt-in". CONTEXT.md remains a glossary: definitions only, no implementation detail. *Source:* ADR 0002 Domain terms ("folded in once that PR lands, or by SEI-9 — whichever comes second"). SEI-8's PR landed at `4499e87`, so SEI-9 is second and the obligation is live and unmet.

**R13 `[CHANGE]` — Correct the dangling module-docstring reference.** `src/ledger/ledger.py` line 3 cites `.build-pipeline/subphase-p1s1.md`, which does not exist (pipeline scaffolding). The docstring must cite only paths that resolve, pointing at the durable records — `docs/decisions/0001-non-positive-amounts.md` and `docs/decisions/0002-trial-balance-return-shape.md` — per the repo convention that "Reasoning and trade-offs live in `docs/decisions/`". The four existing bullets are retained; only the dangling path is replaced. *Source:* carried defect; CONTEXT.md preamble; README.md.

### Validation

**R14 `[VERIFY]` — Required test coverage exists.** At minimum a test each for: a balanced posting, a rejected unbalanced posting, and the trial balance. *Source:* issue validation list.

**R15 `[VERIFY]` — `pytest -q` passes.** Exits 0, zero failures/errors, collected count no lower than before this subphase's edits. *Source:* issue validation list; CLAUDE.md.

## Acceptance criteria (mechanically checkable)

| # | Assertion | Checked by |
|---|---|---|
| A1 | Balanced posting moves both balances and records both histories; `post()` returns a `JournalEntry` carrying the memo. | `test_post_balanced_entry_moves_both_balances` (PO-1) |
| A2 | An unbalanced entry raises `UnbalancedEntry` and leaves every balance and history dict-equal to a pre-call snapshot — including where the entry's *first* posting would have been valid alone. | `test_unbalanced_entry_leaves_no_partial_state` (PO-2) |
| A3 | `sum(r.debit.cents - r.credit.cents for r in tb.rows) == 0`, `tb.total_debits == tb.total_credits`, `tb.is_balanced` true, over a ledger with >=2 entries across >=3 kinds. | `test_trial_balance_sums_to_zero` (PO-3) |
| A4a | `git diff 5c28f22 -- src/ledger/account.py src/ledger/money.py tests/test_account.py tests/test_money.py` is **empty**. | direct git check |
| A4b | AST walk of `ledger.ledger` yields exactly `{"InvalidAmount"}` imported from `account`. | `test_ledger_does_not_touch_account` (PO-4) |
| A5 | `trial_balance()` returns a `TrialBalance`; `.rows` equals an explicit expected tuple; totals are `Money`; `.is_balanced is True`; `tb["Cash"] == Money(10_000)`; `tb["Owner's Equity"] == Money(-10_000)`; `.rows` is a `tuple`. | `test_trial_balance_returns_object_with_required_surface` (PO-5), `test_trial_balance_rows_is_a_tuple` |
| A6a | Accounts opened Bank Loan / Sales / Cash / Owner's Equity render as `["Cash","Bank Loan","Owner's Equity","Sales"]` **and** `!= [a.name for a in book.accounts()]`. | `test_report_order_is_classification_not_posting_order` (PO-6) |
| A6b | Two assets opened Cash-then-Bank render `["Bank","Cash","Owner's Equity"]` — name tie-break, not insertion order. | `test_report_order_ties_broken_alphabetically_within_kind` |
| A6c | Row order derives from `AccountKind`'s declaration order programmatically (no second hard-coded order list that could drift). | read of `Ledger.trial_balance()` |
| A7 | `"OUT OF BALANCE by 0.90 USD" in str(unbalanced_tb)` with no caller-side check; `"OUT OF BALANCE" not in str(balanced_tb)`; `str(TrialBalance(rows=()))` renders without raising. | `test_str_announces_out_of_balance_unprompted` (PO-7), `test_str_renders_with_no_rows` |
| A8a | `open_account("Cash","asset")` raises `TypeError`, `open_account("", AccountKind.ASSET)` raises `ValueError`, each leaving `book.accounts() == []`. | `test_open_account_rejects_kind_that_is_not_an_accountkind`, `test_open_account_rejects_empty_name` |
| A8b | Re-opening an open name raises `DuplicateAccount`; the existing account is identity-unchanged with original kind, balance, history. | `test_duplicate_account_rejected_without_mutating_state` |
| A8c | `LedgerAccount.name/.kind/.currency/.balance` raise `AttributeError` on assignment; `history()` returns a copy that cannot mutate the account. | `test_ledger_account_public_surface_cannot_break_invariants` |
| A9 | `trial_balance.py` has no import of `ledger`; its only intra-package import is `.money`. No `Book`, `ACCOUNT_KINDS`, `report_sort_key`, `book.py`, `tui.py` under `src/`. | grep / `ls src/ledger/` |
| A10a | `Money(0)` and `Money(-500)` postings each raise `InvalidAmount`, leaving both accounts at `Money(0)` with empty histories. | `test_non_positive_amount_rejected[-500]`, `[0]` (PO-8) |
| A10b | An entry whose *first* posting is valid and *second* is `Money(0)` still raises `InvalidAmount` with no state change (kills a validate-`postings[0]`-only mutant). | `test_non_positive_amount_rejected_when_not_first_posting` |
| A10c | Unknown account, single-posting entry, and currency mismatch each raise their named error with no state change. | `test_unknown_account_rejected_without_mutating_state`, `test_fewer_than_two_postings_rejected_without_mutating_state`, `test_currency_mismatch_rejected_without_mutating_state` |
| A11 | No public callable accepts a signed amount as direction: `Posting.direction` is a `Direction` enum; `post()` rejects `cents <= 0`; `TrialBalanceRow` exposes separate `debit`/`credit`. Signed values only in `LedgerAccount._balance` and `TrialBalance.__getitem__`. | read of `ledger.py` + `trial_balance.py` |
| A12 | `CONTEXT.md` contains a `## Trial balance` heading after `## Accounts`, and under it the four bolded terms in `**Term**` / `: definition` form; contains "never the order postings happened to arrive in" under Report order and "never opt-in" under Out of balance; at least one link to ADR 0002. No code identifiers. | direct read |
| A13 | `grep -rn "\.build-pipeline" src/` returns no matches. Every path cited in `ledger.py`'s module docstring resolves, and the docstring cites both ADR 0001 and ADR 0002. | grep + path existence |
| A14 | Suite includes >=1 test each for balanced posting, rejected unbalanced posting, trial balance — satisfied by PO-1/PO-2/PO-3. | test-name inventory |
| A15 | `pytest -q`: exit 0, `N passed`, no `failed`/`error`/`skipped`, `N` not lower than before this subphase's edits. | `pytest -q` |

## Invariants

- **I1** Amounts are strictly positive magnitudes; no posting accepts `cents <= 0`. *(ADR 0001)*
- **I2** Direction lives in the operation, never in the sign; magnitude and direction stored separately so they cannot contradict. *(ADR 0001)*
- **I3** All-or-nothing postings: no balance moves and no history row is appended for a rejected entry. *(AC2)*
- **I4** History is append-only; `history()` hands back a copy. *(CONTEXT.md)*
- **I5** Debits equal credits after every successful `post()`; the signed sum of `.rows` is always zero. *(AC1, AC3)*
- **I6** Report order is a function of classification alone, derived from `AccountKind`'s declaration order, with a deterministic name tie-break. *(ADR 0002)*
- **I7** Out-of-balance is never opt-in. *(ADR 0002)*
- **I8** `trial_balance.py` stays pure and liftable: no import of `ledger.py`, no I/O. *(ADR 0002)*
- **I9** `Account` and `Money` are frozen for this ticket. *(AC4)*
- **I10** `CONTEXT.md` is a glossary: what words mean, never how anything is built.
- **I11** Classification is immutable after opening. *(ADR 0002's report-order guarantee depends on it)*

## Out-of-scope

- **Reversal** — deferred to SEI-12 by ADR 0001.
- **Reopening ADR 0001 or ADR 0002.** Option 4 of ADR 0002 is a sequencing permission, not a re-openable choice; the public return type is the object.
- **Amending ADR 0002's prose.** Its "Not yet promoted into CONTEXT.md" note goes stale once R12 lands, but the ADR is a locked record; the fold-in is recorded in CONTEXT.md, not by rewriting the ADR.
- **Restoring `.build-pipeline/subphase-p1s1.md`** — scaffolding; R13 removes the dependency rather than restoring the file.
- **Merging `research/trial-balance-shape`** or bringing over `book.py`, `tui.py`, the prototype's dict/row shapes, `ACCOUNT_KINDS`, or `report_sort_key`.
- **Multi-currency ledgers** — single-currency; mismatched currency is a `ValueError`.
- **Persistence or a journal log** — `post()` returns the `JournalEntry`; `Ledger` stores no journal.
- **Broadening `__init__.py`'s `__all__`** beyond what ships.
- **Refactoring `Account`, `Money`, or their tests** — forbidden by AC4.
- **Renaming or reformatting existing passing tests** — they are the mechanical checks named above.
