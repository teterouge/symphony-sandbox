# Context — symphony-sandbox ledger

The shared vocabulary for this codebase. Terms here are canonical: if code, tests, or a
ticket uses one of these words, it means what it means here and nothing else.

This file is a glossary. It records *what words mean*, never *how anything is built*.
Reasoning and trade-offs live in `docs/decisions/`.

## Money and postings

**Money**
: A currency-tagged magnitude held in integer minor units (cents). May be negative — it has
to be, because the difference of two `Money` values is itself `Money`. Being able to
*represent* a negative is not the same as being allowed to *post* one; see **Amount**.

**Amount**
: A strictly positive `Money` magnitude supplied to a posting. Carries no direction. Zero
is not an amount, and neither is a negative. Established by
[ADR 0001](docs/decisions/0001-non-positive-amounts.md).

**Direction**
: Whether a posting credits or debits. Carried by the operation performed (`deposit` /
`withdraw`) and never by the sign of the amount. Direction and magnitude are kept in
separate places precisely so the two can never contradict each other.

**Posting**
: A single recorded balance-changing event, appended to an account's history. A posting
either succeeds completely or does not happen at all — a rejected posting leaves no trace
and moves no balance. There is no such thing as a zero-valued posting.

**Reversal**
: Undoing a prior posting by making an equal posting in the opposite direction. Never a
negative amount. The ledger has no reversal operation yet; the term is pinned here so that
when one is added it is built this way rather than as a sign convention.

## Accounts

**Account**
: An owner, a currency, a running balance, and an append-only history of postings.

**Balance**
: The account's current value — equal to the sum of its postings, each applied in its own
direction.

**History**
: The account's append-only audit trail of postings. Append-only means entries are never
edited or deleted; a mistake is corrected by a **Reversal**, not by rewriting the past.

**Insufficient funds**
: The condition where a debit would exceed the available balance. Distinct from an invalid
**Amount** — one means "you may not take that much", the other means "that is not a
quantity of money you can post at all".

## Trial balance

**Trial balance**
: A point-in-time listing of every account's balance, split into debit and credit columns,
together with the totals of each. Balances when the two totals agree. Established by
[ADR 0002](docs/decisions/0002-trial-balance-return-shape.md).

**Account kind / classification**
: What an account *is* — asset, liability, equity, income, or expense — as distinct from
what it is named. It determines report order.

**Report order**
: The order accounts appear in a trial balance, derived from account classification.
It is never the order postings happened to arrive in.

**Out of balance**
: The condition where total debits and total credits disagree. Detecting it is the trial
balance's reason to exist, so reporting it is never opt-in.
