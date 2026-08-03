# 0001 — Handling of non-positive amounts in `deposit` and `withdraw`

- **Status:** ACCEPTED — **Option 1** (reject any non-positive amount in both methods)
- **Date:** 2026-08-03
- **Issue:** [SEI-8](https://linear.app/seidrfoundry/issue/SEI-8/decide-and-implement-handling-for-non-positive-amounts)
- **Deciders:** escalated to and ratified by the repository owner, answering question 1 of
  `docs/questions/SEI-8.md` with "Answer is A". This is a money-semantics and
  downstream-contract decision, outside the agent's authority to make unilaterally.
- **Supersedes:** nothing. **Superseded by:** nothing.

> **This decision is settled and implemented.** Downstream tickets (SEI-7 `transfer`,
> SEI-9 `Ledger`, SEI-11 `trial_balance`) should build against the rule stated here:
> **an amount is always a strictly positive magnitude; direction is carried by the
> operation, never by the sign.**

## Decision

`Account.deposit` and `Account.withdraw` both reject any amount whose `cents` is not
strictly greater than zero, raising `InvalidAmount(ValueError)`. Validation happens before
any other check and before any state change, so a rejected posting leaves both the balance
and the history exactly as they were.

This is **Option 1** below. Options 2 and 3 were rejected for the reasons recorded there.

## Question

`Money` permits negative values by construction, and `Account` checks nothing. What is the
rule for non-positive amounts passed to `Account.deposit` and `Account.withdraw`?

## Context

`Account.withdraw` carries the marker this issue exists to resolve:

```python
# TODO: reject non-positive amounts -- a negative withdraw is a deposit today
```

Observed behaviour on `origin/main` @ `67d12af`, reproduced before any edit:

```
after deposit 1000:      10.00 USD
after withdraw(-500):    15.00 USD   <-- withdraw CREDITED the account
after deposit(-500):     10.00 USD   <-- deposit DEBITED the account
after withdraw(0):       10.00 USD   <-- silent no-op, still appended to history
```

Two facts established while reproducing, both of which bear on the choice:

1. **A negative `withdraw` bypasses the `InsufficientFunds` guard.** The check is
   `amount.cents > self._balance.cents`, which is false for every negative amount. So the
   sign bug is not merely a mislabelled credit — it is an *unchecked* credit path that
   skips the only balance control the class has. Any option that keeps signed amounts must
   also repair this guard; it does not come for free.
2. **`Money` is deliberately unconstrained.** `Money(-500)` is legal and `Money.__sub__`
   can produce negatives, which is necessary for `Money` to be usable as a difference or a
   delta. The sign rule therefore belongs in `Account`, at the posting boundary — not in
   `Money`. Pushing non-negativity into `Money` would break subtraction and has a far wider
   blast radius.

`history()` records `(kind, amount)` pairs and is the account's audit trail. Whatever rule
is chosen governs what a future reader can conclude from a history row.

## Options considered

### Option 1 — Reject any non-positive amount in both methods

`deposit` and `withdraw` each raise on `amount.cents <= 0`.

- **For:** Direction is carried by the operation and magnitude by the number; the two never
  disagree. A history row is unambiguous. `InsufficientFunds` becomes meaningful again,
  because every `withdraw` is a genuine debit. Failures surface at the call site that made
  the mistake, not three postings later when the balance is wrong.
- **Against:** A caller with a legitimately zero-valued line item (a waived fee, a $0.00
  authorisation) must special-case it rather than posting it.

### Option 2 — Reject negative, allow zero as a no-op that still records history

- **For:** Admits "a zero-value event happened" as a recordable business fact, which some
  ledgers genuinely need. Balance still reconciles against the sum of history, since the
  row contributes nothing.
- **Against:** Zero is far more often an upstream arithmetic bug than an intended posting,
  and this option is precisely the one that swallows it silently — the row lands in the
  audit trail and the balance never moves, so nothing downstream ever notices. It also
  admits rows that are indistinguishable from noise, diluting the trail this class exists
  to keep.

### Option 3 — Allow signed amounts deliberately, documented as the reversal mechanism

- **For:** Requires no behavioural change, and reversal is a real need in any ledger.
- **Against:** This is the accounting anti-pattern, not the accounting answer. Double-entry
  bookkeeping reverses a debit with an opposite *credit*, not with a negative debit,
  precisely so that every posting's sign is redundant with its direction and the two can be
  cross-checked. Overloading sign destroys that check: `("withdraw", Money(-500))` in
  history cannot be distinguished, after the fact, from a data-entry error. It also demands
  *more* code, not less, because the `InsufficientFunds` guard must be rewritten to handle
  the credit path it currently skips (finding 1 above). It is the status quo only by
  accident — no one chose it.

## Rationale

**Option 1 was recommended and ratified.**

The deciding argument is an asymmetry in reversibility. Rejecting zero is a constraint that
can be loosened later without breaking any existing caller — code that never passes zero is
unaffected the day zero becomes legal. Accepting zero cannot be tightened later, because by
then callers depend on it and every one of them breaks. When two options are otherwise close
and one is a one-way door, take the reversible one and loosen on evidence.

There was no such evidence: the ledger has no zero-value business event, and
`withdraw(Money(0))` used to append a row that changed nothing — noise, not signal.

Option 3 is rejected on its own merits regardless of the zero question, for the reasons
above: it is the pattern double-entry bookkeeping was designed to avoid, and here it also
carries an active security-shaped defect.

**On the exception type.** Raise a domain exception `InvalidAmount(ValueError)` rather than
a bare `ValueError`. Subclassing `ValueError` satisfies the issue's literal wording and any
`pytest.raises(ValueError)`, while giving callers something specific to catch — mirroring
the existing `InsufficientFunds`. This was escalated as question 2 of
`docs/questions/SEI-8.md` and left unanswered; it was taken under a recorded assumption
noted there, because the choice is backwards-compatible in both directions — anything
catching `ValueError` works either way, so it is not a one-way door and did not justify
blocking the ticket for a second round of human latency.

**On validation order.** In `withdraw` the amount is checked *before* the funds check.
This matters and is not incidental: `amount.cents > self._balance.cents` is false for every
negative amount, so validating second would let a negative withdraw slip past
`InsufficientFunds` and credit an empty account. A caller passing a negative should be told
the amount is invalid, not that they have insufficient funds.

**Consequence scheduled, not solved here.** Under Option 1 the ledger has no reversal
mechanism at all. That is the correct outcome for this ticket — reversal deserves an
explicit paired operation with its own audit semantics, not a sign convention smuggled in
as a side effect. Filed as its own issue (question 3, recommendation taken); see
*Follow-up* below.

## Domain terms

Ratified. Mirrored in `CONTEXT.md`, which is the canonical glossary.

- **Amount** — a strictly positive `Money` magnitude supplied to a posting. Carries no
  direction.
- **Direction** — whether a posting credits or debits, carried by the operation
  (`deposit` / `withdraw`) and never by the sign of the amount.
- **Posting** — a single recorded balance-changing event, appended to the account's history.
- **Reversal** — undoing a prior posting by making an equal posting in the opposite
  direction. Never a negative amount.

## Consequences

- `deposit(Money(0))`, `deposit(Money(-n))`, `withdraw(Money(0))`, `withdraw(Money(-n))`
  all raise `InvalidAmount`, which is a `ValueError`.
- No history row is appended for a rejected posting; a rejected call leaves the account
  exactly as it was.
- `Money` is unchanged and may still hold or produce negative values. The rule is a
  *posting* constraint, not a *representation* constraint.
- The unchecked-credit path through `InsufficientFunds` is closed.
- The ledger has no reversal mechanism. This is deliberate — see *Follow-up*.

### For downstream tickets

- **SEI-7 (`transfer`)** — compose it from a `withdraw` then a `deposit`, both positive.
  Do not model the debit leg as a negative deposit.
- **SEI-9 (`Ledger`, double-entry)** — direction is the operation. Do not reintroduce
  signed amounts as a second, parallel way to express direction; that is the double-counting
  failure this decision exists to prevent.
- **SEI-11 (`trial_balance`)** — may present signed *totals* for display. That is a
  reporting concern and does not change the posting rule.

## Follow-up

Reversal has no sanctioned mechanism under this decision, and the accidental one (negative
amounts) is now closed. [SEI-12](https://linear.app/seidrfoundry/issue/SEI-12/add-an-explicit-reversal-operation-to-account)
tracks adding an explicit paired reversal operation with its own audit semantics, so that
whoever writes SEI-9 does not reach for negative amounts to express a correction.

## Verification

Reproduced on `origin/main` @ `67d12af` before the change:

```
after deposit 1000:      10.00 USD
after withdraw(-500):    15.00 USD   <-- withdraw CREDITED
after deposit(-500):     10.00 USD   <-- deposit DEBITED
after withdraw(0):       10.00 USD   <-- silent no-op, still recorded
empty account, withdraw(-500) -> balance 5.00 USD   <-- InsufficientFunds BYPASSED
```

After the change all five are refused with `InvalidAmount`, balances and history are
untouched, and `pytest -q` reports **22 passed** (7 pre-existing, 15 new boundary tests in
`tests/test_account.py`).
