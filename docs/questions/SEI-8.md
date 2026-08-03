# SEI-8 — Open questions

Status: RESOLVED — question 1 answered by the owner; questions 2 and 3 taken under
recorded assumption (see each). Nothing here is still blocking.

Escalated rather than decided because this hits two of the listed tripwires: it is a
money-semantics rule, and the issue states outright that later tickets build on whatever is
chosen — an API contract. Full analysis is in `docs/decisions/0001-non-positive-amounts.md`,
now **ACCEPTED**; this file is the short version and is kept only as the audit trail of how
the decision was reached.

---

## 1. What is the rule for non-positive amounts in `deposit` and `withdraw`?

**Unblocks:** SEI-8 itself, plus 3 queued tickets that all encode a sign convention —
SEI-7 (`Account.transfer()`, composes deposit+withdraw), SEI-9 (`Ledger` aggregate
enforcing double-entry), SEI-11 (shape of `Ledger.trial_balance()`). SEI-9 is the
load-bearing one: double-entry and signed amounts are two different ways to represent the
same thing, and picking both is how ledgers end up double-counting.

**Options**
- (a) **Reject any non-positive amount in both methods** — direction lives in the method
  name, magnitude in the number, and the two can never disagree. Costs callers with a
  genuine $0.00 line item a special case.
- (b) **Reject negative, allow zero as a recorded no-op** — admits "a zero-value event
  happened" as a real fact. Also silently swallows upstream arithmetic bugs that compute 0,
  since the row lands in history and the balance never moves.
- (c) **Allow signed amounts as the documented reversal mechanism** — no behaviour change,
  but it is the pattern double-entry bookkeeping exists to avoid, and it needs *more* code
  than (a), not less (see facts below).

**Recommendation:** (a) — rejecting zero is reversible later without breaking any caller;
accepting zero is not, because by then callers depend on it. Two close options, one of them
a one-way door: take the reversible one and loosen if evidence for $0 postings appears.

**Facts established:** Reproduced on `origin/main` @ `67d12af` — `withdraw(Money(-500))`
credits the account, `deposit(Money(-500))` debits it, `withdraw(Money(0))` appends a
history row that changes nothing. Two things I found that the issue does not mention:
(i) a negative `withdraw` also **bypasses the `InsufficientFunds` guard**, because
`amount.cents > balance.cents` is false for any negative — so option (c) is not "keep the
status quo", it is "keep the status quo *and* repair an unchecked credit path";
(ii) the rule has to live in `Account`, not `Money`, because `Money.__sub__` must be able
to produce negatives to work at all. Baseline suite: 7 passed.

**Answer:**
<!-- write below this line -->
Answer is A

> **Actioned.** Option (a) — reject any non-positive amount in both methods — is
> implemented and ratified in ADR 0001. Boundary tests cover `-500`, `-1`, `0`, and `+1`
> for both `deposit` and `withdraw`.

---

## 2. Bare `ValueError`, or a domain exception `InvalidAmount(ValueError)`?

**Unblocks:** the same 3 tickets — whatever is raised here is what SEI-7 and SEI-9 must
catch or propagate. Cheap to settle now, annoying to change once callers catch it.

**Options**
- (a) **`InvalidAmount(ValueError)`** — callers can catch the specific case; still satisfies
  the issue's literal "raise `ValueError`" and any `pytest.raises(ValueError)`, since it is
  a subclass. Mirrors the existing `InsufficientFunds`.
- (b) **Bare `ValueError`** — matches the issue text exactly, one less name in the module.

**Recommendation:** (a) — the module already models its other failure as a named domain
exception (`InsufficientFunds`); a bare `ValueError` next to it would be the odd one out,
and subclassing means nothing that expects `ValueError` breaks.

**Facts established:** `InsufficientFunds(Exception)` already exists in
`src/ledger/account.py` and is asserted on directly in `tests/test_account.py`. Note it
derives from `Exception`, not `ValueError`.

**Answer:**
<!-- write below this line -->

> **Left blank — proceeded under recorded assumption, took recommendation (a):**
> `InvalidAmount(ValueError)`. Reasoning for not re-parking the ticket on this: the choice
> is compatible in both directions, since `InvalidAmount` *is* a `ValueError`. Any caller
> written against either answer works under the other, so this is not a one-way door and
> did not warrant blocking SEI-8 for another round of human latency after the load-bearing
> question had already been answered. Trivially reversible if you disagree — say so on the
> PR and it becomes a one-line change. A test asserts `pytest.raises(ValueError)` catches
> it, so the issue's literal wording is satisfied either way.

---

## 3. If (1) lands on (a) or (b), should reversal get its own ticket?

**Unblocks:** SEI-9 — a double-entry `Ledger` will need to express corrections, and if
there is no sanctioned mechanism, whoever writes it will reach for negative amounts and
quietly reintroduce exactly what (1) just ruled out.

**Options**
- (a) **File a follow-up issue** for an explicit paired reversal operation with its own
  audit semantics.
- (b) **Leave it** — no reversal need has been demonstrated yet; add it when one is.

**Recommendation:** (a) — but as a *separate* issue, not folded into SEI-8. Options (a)/(b)
in question 1 both remove the only (accidental) way to undo a posting, so the gap is real
and worth naming before SEI-9 runs into it. I have not filed it, since it is only coherent
once question 1 is answered.

**Facts established:** Nothing in the current `Account` API can undo a posting except
passing a negative amount, which is the behaviour under review. `history()` is append-only
with no correction concept.

**Answer:**
<!-- write below this line -->

> **Left blank — proceeded under recorded assumption, took recommendation (a):** filed
> [SEI-12 — Add an explicit reversal operation to `Account`](https://linear.app/seidrfoundry/issue/SEI-12/add-an-explicit-reversal-operation-to-account),
> in Backlog, as a *separate* issue rather than folding it into SEI-8. Reasoning for not
> re-parking: filing a backlog ticket commits nobody to anything and locks no semantics —
> it is a note-to-future-self, and the alternative (b, "leave it") risks SEI-9 silently
> reinventing signed amounts. Close it if you disagree; nothing depends on it.

