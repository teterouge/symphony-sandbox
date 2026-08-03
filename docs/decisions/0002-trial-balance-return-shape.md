# 0002 — Return shape of `Ledger.trial_balance()`

- **Status:** ACCEPTED — **Option 3** (a `TrialBalance` object), with Option 4 sanctioned as
  a sequencing fallback
- **Date:** 2026-08-03
- **Issue:** [SEI-11](https://linear.app/seidrfoundry/issue/SEI-11/prototype-what-shape-should-ledgertrial-balance-return)
- **Deciders:** escalated to and ratified by the repository owner, answering question 1 of
  `docs/questions/SEI-11.md` with "C with D as honest fallback". This is an API contract
  that later work builds against, so it is outside the agent's authority to settle
  unilaterally.
- **Supersedes:** nothing. **Superseded by:** nothing.
- **Related:** [ADR 0001](./0001-non-positive-amounts.md) — amounts are unsigned magnitudes
  and direction is carried by the operation. This decision is downstream of that rule.

> **This decision is settled. It is binding on [SEI-9](https://linear.app/seidrfoundry/issue/SEI-9/add-a-ledger-aggregate-enforcing-double-entry-across-accounts),**
> which is the ticket that actually builds `trial_balance()`. `Ledger` does not exist yet,
> so there are no existing callers to break — and equally, no second chance to pick the
> shape cheaply once callers exist.

## Decision

`Ledger.trial_balance()` returns a **`TrialBalance` object** — not a `dict[str, Money]`,
and not a bare `list[TrialBalanceRow]`.

Required surface:

- `.rows` — ordered by **account classification, not posting order**; each row carries the
  account name, its kind, and its debit and credit amounts in separate fields
- `.total_debits`, `.total_credits` — `Money`
- `.is_balanced` — `bool`
- `__getitem__` — so `tb["Cash"]` returns that account's signed balance
- `__str__` — renders a trial balance, and **states the out-of-balance condition without
  being asked**

This is **Option 3** below. Options 1 and 2 were rejected for the reasons recorded there.
Option 4 is a sanctioned way to *sequence* the work, not a fourth outcome.

## Question

`Ledger.trial_balance()` does not exist yet. Before it is built, what does it hand back?
Every future caller is written against that shape, and the choice is hard to argue on
paper because all three candidates can be made to work — they differ in what they force
each *caller* to write.

## Context

The question was settled by building a throwaway prototype rather than by argument, per the
`prototype` skill's LOGIC branch. It lives on branch
[`research/trial-balance-shape`](https://github.com/teterouge/symphony-sandbox/tree/research/trial-balance-shape)
@ `5549925` and is **never merged**:

- `src/ledger/_prototype_trial_balance/shapes.py` — all three shapes, pure and I/O-free,
  plus the four caller tasks implemented against each
- `book.py` — a minimal posting log and one shared 6-entry sample book
- `tui.py` — a throwaway shell to drive it by hand: `python -m ledger._prototype_trial_balance.tui`

All three shapes were built over the **same** sample book, then made to answer the same
four questions a real caller will ask — **report**, **lookup one account**, **does it
balance**, **export** — so the comparison is twelve concrete caller implementations rather
than prose. Three findings came out of that exercise which the issue text did not
anticipate, and all three bear directly on the choice:

1. **A dict does not "lose ordering" — it silently hands back the wrong one.** Python dicts
   are insertion-ordered, so `dict[str, Money]` returns *posting* order. On the sample book
   that is `Cash, Owner's Equity, Equipment, Sales, Rent Expense, Bank Loan, Inventory,
   Accounts Payable` — which renders as a plausible-looking but **incorrect** trial balance.
   Nothing about it looks broken. Correct report order requires the account classification,
   which the dict shape carries nowhere at all.
2. **`__getitem__` hands the object the dict's only real advantage.** Single-account lookup
   is the one task the dict wins outright (`tb["Cash"]`). Five lines on the object make it
   identical. The row list, by contrast, degrades to an O(n) scan with the caller
   reassembling the signed balance from the debit and credit columns by hand.
3. **Only the object makes an unbalanced book loud.** With a deliberately unbalanced entry
   posted, all three shapes *can* compute the discrepancy — if the caller writes the check.
   Only the object says `OUT OF BALANCE by 90.00 USD` unprompted.

Measured on the prototype: the dict's JSON export is 10 lines and carries no account kind;
the row and object exports are 50 and 56 lines and do carry it. `TrialBalance` costs 57
lines, 17 of which are `__str__` and 5 `__getitem__`.

## Options considered

### Option 1 — `dict[str, Money]`

Account name to signed balance; positive is a debit balance.

- **For:** Simplest to build. Best single-account lookup, `tb["Cash"]`. Trivially
  serialisable.
- **Against:** Carries no debit/credit split, no account classification, and no totals, so
  every caller that *prints* a trial balance re-derives all three — and re-derives them
  differently. Silently yields posting order rather than report order (finding 1), which is
  a wrong answer that looks right. Worst of the three to walk back: callers index a dict
  directly, so changing the shape later is a breaking change at every call site.

### Option 2 — `list[TrialBalanceRow]`

Ordered rows of (account, kind, debit, credit).

- **For:** Prints and exports directly. Report ordering and the debit/credit columns come
  for free, and the account kind survives into the export.
- **Against:** Totals do not come for free — every caller sums them itself. Single-account
  lookup degrades to an O(n) scan in which the caller reassembles the signed balance by
  hand. The balance check remains opt-in.

### Option 3 — a `TrialBalance` object

`.rows`, `.total_debits`, `.total_credits`, `.is_balanced`, `__getitem__`, `__str__`.

- **For:** Every one of the four caller tasks collapses to a single call. Recovers the
  dict's lookup ergonomics via `__getitem__` (finding 2). It is the only shape where the
  out-of-balance alarm is on by default (finding 3). Being a real type, it can grow
  behaviour later without changing its own signature.
- **Against:** The most machinery — 57 lines, 17 of it formatting. On a `Ledger` that does
  not exist yet, that is code written ahead of a proven need.

### Option 4 — ship Option 2 now, add Option 3 later

- **For:** Less code on `main` today; the object's machinery only gets written once it has
  earned its keep.
- **Against:** Needs the discipline to actually finish. Leaves callers writing their own
  totals and their own balance checks in the interim — which is exactly the duplication the
  decision is meant to prevent.

## Rationale

**Option 3 was recommended and ratified.**

The deciding argument is what a trial balance is *for*. Its entire job is catching the
condition where debits and credits disagree. A shape in which that alarm is opt-in — where
the caller has to remember to ask — is the wrong default for the one report whose reason to
exist is asking that question. Findings 1 and 3 are the same failure in two guises: both
are cases where the wrong answer is silent and looks correct.

Finding 2 removed the only genuine counter-argument. "The dict is nicer to look things up
in" is true, and it stops being true for six lines of `__getitem__`. Once lookup is a tie,
the dict has nothing left to recommend it but its own smallness, while carrying the largest
reversal cost of the three.

**On the cost objection.** Option 3's 57 lines are the honest price, and the prototype is
what made it honest — it was measured, not estimated. Against it: those lines are written
once, whereas the alternative is every caller re-deriving totals, ordering, and the balance
check, differently each time. `report__dict` in the prototype is fifteen lines the caller
writes; `report__object` is one.

**On "C with D as honest fallback".** Read as a single decision, not two. Option 4 is
permission to *sequence* the work — land Option 2's ordered rows first if the object's
machinery is not yet earning its keep — on the standing condition that the public return
type ends up as the object. Because `TrialBalance` is a strict superset of the row list,
that upgrade is additive rather than breaking. It is **not** a second decision to re-open
at implementation time. This reading is recorded in `docs/questions/SEI-11.md` and on
SEI-9, so it can be corrected in one place if wrong.

**Consistency with ADR 0001.** Amounts remain unsigned magnitudes at the posting boundary;
direction is carried by the operation. A trial balance is a *reporting* concern, and ADR
0001 explicitly permits signed totals for display. The chosen shape goes further and keeps
debit and credit in **separate fields** rather than reintroducing sign as a parallel way to
express direction — which is the failure mode ADR 0001 exists to prevent. `__getitem__`
returns a signed convenience value for lookup; the rows themselves never rely on sign.

## Domain terms

- **Trial balance** — a point-in-time listing of every account's balance, split into debit
  and credit columns, together with the totals of each. Balances when the two totals agree.
- **Account kind / classification** — what an account *is* (asset, liability, equity,
  income, expense), as distinct from what it is named. It determines report order.
- **Report order** — the order accounts appear in a trial balance, derived from account
  classification. Never the order postings happened to arrive in.
- **Out of balance** — the condition where total debits and total credits disagree.
  Detecting it is the trial balance's reason to exist, so reporting it is never opt-in.

Not yet promoted into `CONTEXT.md`: that file is created on the unmerged SEI-8 branch
(PR [#2](https://github.com/teterouge/symphony-sandbox/pull/2)), and adding a second
version here would collide with it. These terms should be folded in once that PR lands, or
by SEI-9 — whichever comes second.

## Consequences

- `Ledger.trial_balance()` has a fixed public return type before `Ledger` is written. SEI-9
  implements to it rather than choosing.
- Callers never sum totals, sort rows, or write their own balance check. Printing a trial
  balance is `print(ledger.trial_balance())`.
- The `Ledger` package gains a `TrialBalance` type and a row type as part of its public
  surface, and owns their formatting.
- Report order depends on account classification, so `Ledger` must know each account's kind.
  **This is a real prerequisite, not a detail** — it is the one thing the chosen shape needs
  that the current `Account` does not provide.

### For downstream tickets

- **SEI-9 (`Ledger`)** — build the surface listed under *Decision*. Lift `TrialBalance` and
  `TrialBalanceRow` from `shapes.py` on the research branch largely as-is; that module is
  pure and I/O-free precisely so it can be. `book.py` and `tui.py` are throwaway scaffolding
  and stay on that branch. Two constraints are load-bearing and easy to get silently wrong:
  **rows are ordered by classification, never by posting order**, and **`__str__` states the
  out-of-balance condition without being asked**.
- **SEI-9** must also settle where an account's kind comes from, since `Account` does not
  carry one today. The prototype used a static `ACCOUNT_KINDS` map, which is scaffolding,
  not a proposal.

## Verification

The prototype was run over the shared sample book with all three shapes, including the
deliberately unbalanced entry:

```
printf 'a\nx\n3\nq\n' | python -m ledger._prototype_trial_balance.tui
```

Shape 1 renders in posting order (`Cash, Owner's Equity, Equipment, Sales, Rent Expense,
Bank Loan, Inventory, Accounts Payable`). Shape 3 renders in report order and prints
`OUT OF BALANCE by 90.00 USD` unprompted; shapes 1 and 2 print nothing about it unless the
caller asks.

The prototype touches no production module and adds no tests, by design. `pytest -q`
reports **7 passed**, unchanged from `origin/main` @ `67d12af`.
