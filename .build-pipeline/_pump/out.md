# Phase Master Architecture — `ledger-core` (SEI-9)

**Phase:** `ledger-core` · **Subphases:** `a` (single) · **Ticket:** SEI-9 — add a `Ledger` aggregate enforcing double-entry across accounts
**Target repo:** `C:\Users\red\dev\symphony-workspaces\SEI-9` · **Base:** `5c28f22` · **Implementation present at:** `daaec1c` / `657aacf` (43 tests passing)
**Binding decisions:** ADR 0001 (ACCEPTED), ADR 0002 (ACCEPTED, explicitly binding on SEI-9)
**Sources consumed:** `docs/decisions/0001-non-positive-amounts.md`, `docs/decisions/0002-trial-balance-return-shape.md`, `CONTEXT.md`, `CLAUDE.md`, `README.md`, `docs/questions/SEI-8.md`, `.build-pipeline/artifacts/spec-ledger-core-a.md`, `.build-pipeline/artifacts/build-plan-ledger-core-a.md`, and the five source modules plus four test modules named below.

This architecture is written **against an implementation that already exists at HEAD**. Its job is therefore to state the design that is actually there, name every boundary and contract it relies on, and record — with alternatives and kill triggers — the decisions it embodies, so the auditor and any future subphase have something falsifiable to check the code against. Nothing here is aspirational; every element cites the source that requires it or the file that realizes it.

---

## 1. Approach anchor

The locked approach is set by **ADR 0002 (Option 3, ratified)**: `Ledger.trial_balance()` returns a **`TrialBalance` object** — not `dict[str, Money]`, not a bare `list[TrialBalanceRow]` — carrying `.rows` (ordered by account **classification**, each row holding account name, kind, and debit and credit in *separate* fields), `.total_debits`, `.total_credits`, `.is_balanced`, `__getitem__`, and a `__str__` that **states the out-of-balance condition without being asked**. ADR 0002 further instructs SEI-9 to lift `TrialBalance`/`TrialBalanceRow` from the research-branch prototype largely as-is, to leave `book.py`/`tui.py`/`ACCOUNT_KINDS` behind, and — the load-bearing prerequisite — to **settle where an account's kind comes from**, since `Account` does not carry one. ADR 0001 is upstream of all of this: an amount is always a strictly positive magnitude, direction is carried by the operation, and SEI-9 must **not** reintroduce signed amounts as a second, parallel way to express direction.

**Load-bearing assumptions inherited from the approach**

| # | Assumption | Source |
|---|---|---|
| LA1 | `Ledger` has no callers yet, so the public return type can be fixed once, cheaply, and never again. | ADR 0002 preamble |
| LA2 | `TrialBalance` is a strict superset of the row list, so Option 4 is a *sequencing* permission, not a re-openable outcome. | ADR 0002 Rationale, "On 'C with D as honest fallback'" |
| LA3 | Report order is a function of **classification**; posting/insertion order is a wrong answer that looks right. | ADR 0002 finding 1; `CONTEXT.md` → Report order |
| LA4 | Out-of-balance detection is the report's reason to exist, so it is never opt-in. | ADR 0002 finding 3; `CONTEXT.md` → Out of balance |
| LA5 | Magnitude and direction are stored in separate places precisely so they cannot contradict. | ADR 0001; `CONTEXT.md` → Amount, Direction |
| LA6 | There is **no sanctioned reversal mechanism** in this phase (SEI-12 owns it), so nothing here may reach for a negative amount to express a correction. | ADR 0001 Follow-up |

**Kill triggers on the approach itself** (would send this back to the approach gate, not be resolved here)

- **KT-A1** — A caller appears that genuinely needs `trial_balance()` to be a plain mapping or a bare row list (e.g. a serialization boundary that cannot import the package). ADR 0002's cost argument was measured against *four* caller tasks; a fifth that the object makes materially worse reopens it.
- **KT-A2** — A demonstrated need for zero-valued or signed postings (ADR 0001 explicitly frames rejecting zero as the *reversible* direction, to be loosened on evidence).
- **KT-A3** — A requirement for report order that is **not** derivable from classification alone (per-jurisdiction chart of accounts, user-configurable ordering). LA3 collapses and ordering becomes a configured input rather than a derived property.

**Phase requirements.** AC1–AC4 are the Linear acceptance criteria; R1–R15 are the finer-grained requirements of the locked spec (`.build-pipeline/artifacts/spec-ledger-core-a.md`). Mapping: **AC1** → R1; **AC2** → R2, R10; **AC3** → R3, R5, R6, R7, R8, R9, R11; **AC4** → R4. R12/R13 are carried documentation obligations; R14/R15 are validation requirements.

---

## 2. Component decomposition

All components live under the repo's decided layout (`src/` layout, Python 3.11+, type hints on new code — `CLAUDE.md`). No new package, no new dependency, no new directory is introduced; the phase adds two modules to the existing `ledger` package.

### C1 — `Money` (frozen; pre-existing)
`src/ledger/money.py`
Represents a currency-tagged magnitude in integer minor units and refuses cross-currency arithmetic.
↳ **serves:** AC4 (R4)
↳ **constraint:** byte-identical to base `5c28f22`. `Money` is deliberately unconstrained in sign — ADR 0001 finding 2 establishes that non-negativity belongs at the *posting* boundary, never in `Money`, because `__sub__` must be able to produce a negative.

### C2 — `Account` + posting-boundary errors (frozen; pre-existing)
`src/ledger/account.py`
Single-owner account with an unsigned balance, an `InsufficientFunds` guard, and the ADR 0001 positive-amount rule; also **declares `InvalidAmount`**, the package-wide meaning of "that is not a quantity of money you can post".
↳ **serves:** AC4 (R4), and — via `InvalidAmount` only — AC2 (R10)
↳ **constraint:** byte-identical to base. `Ledger` does **not** use the `Account` class; see D2.

### C3 — `Ledger` (the aggregate; new)
`src/ledger/ledger.py` → `class Ledger`
Owns the chart of accounts, owns each account's classification, and is the **only** component permitted to mutate ledger state. Enforces double-entry by validating an entire journal entry before applying any part of it, and derives the trial balance in classification order.
↳ **serves:** AC1 (R1), AC2 (R2, R10), AC3 (R3, R6, R8, R11), AC4 (R4 — it is what makes *not* touching `Account` possible)

### C4 — `LedgerAccount` (the per-account record; new)
`src/ledger/ledger.py` → `class LedgerAccount`
Holds one account's name, immutable classification, currency, **signed** balance, and append-only history, and exposes them read-only. Mutation is available only through the module-internal `_apply`, which `Ledger.post()` calls after validation.
↳ **serves:** AC1 (R1), AC2 (R2), AC3 (R3, R8), AC4 (R4)

### C5 — Chart-of-accounts vocabulary and failure taxonomy (new)
`src/ledger/ledger.py` → `AccountKind`, `Direction`, `Posting`, `JournalEntry`, `UnbalancedEntry`, `UnknownAccount`, `DuplicateAccount`
The value types callers speak in, plus the named failure modes. `AccountKind`'s **declaration order is the report order** and is the single source of truth for it (D3). `Direction` is the sole carrier of debit/credit, honouring LA5.
↳ **serves:** AC1 (R1), AC2 (R2), AC3 (R6, R8, R11)

### C6 — `TrialBalance` / `TrialBalanceRow` (the report shape; lifted)
`src/ledger/trial_balance.py`
The ADR 0002 return shape: totals, balanced-ness, name lookup, a renderer that raises the out-of-balance alarm unprompted, plus the prototype's `to_dict()` export. Pure and I/O-free; **must not import `ledger.py`**, so it stays as liftable as the prototype was.
↳ **serves:** AC3 (R5, R7, R9, R11)

### C7 — Package facade
`src/ledger/__init__.py`
Publishes exactly the phase's public surface via `__all__`; it is the contract external callers are entitled to depend on.
↳ **serves:** AC1 (R1), AC3 (R5) — and bounds blast radius for AC4 (R4) by keeping `Account` a peer export rather than a dependency.

### C8 — Verification suite
`tests/test_ledger.py`, `tests/test_trial_balance.py` (new); `tests/test_account.py`, `tests/test_money.py` (frozen)
Executable statement of every invariant below, including two structural tests that no runtime behaviour would otherwise pin: the AST import-boundary check and the read-only-surface check.
↳ **serves:** AC1–AC4 (R14, R15); frozen files serve AC4 (R4).

### C9 — Domain record
`CONTEXT.md`, `docs/decisions/0001-*.md`, `docs/decisions/0002-*.md`, module docstrings
The glossary (what words mean) and the decision records (why). ADR 0002's four terms are folded into `CONTEXT.md`; module docstrings cite only paths that resolve, per the repo convention that reasoning lives in `docs/decisions/`.
↳ **serves:** R12, R13 — and indirectly LA3/LA4, which survive only if the "never posting order" and "never opt-in" clauses survive the fold.

*Every requirement AC1–AC4 and R1–R15 appears after at least one component's `serves`; every component serves at least one. Full allocation in §8.*

---

## 3. Interfaces

Every boundary below is explicit, directional, and owned by exactly one component.

### IF-1 — Caller → `Ledger` (public aggregate API) · owned by **C3**
```
open_account(name: str, kind: AccountKind) -> LedgerAccount
accounts() -> list[LedgerAccount]
post(memo: str, postings: Sequence[Posting]) -> JournalEntry
trial_balance() -> TrialBalance
Ledger(currency: str = "USD")
```
Failure contract (part of the interface, not an implementation detail):

| Raised | Condition | Requirement |
|---|---|---|
| `ValueError` | `open_account` name not a non-empty `str`; or a posting's currency ≠ ledger currency | R1, R2 |
| `TypeError` | `open_account` kind is not an `AccountKind` member | R8 |
| `DuplicateAccount` | name already open | R8 |
| `UnbalancedEntry` | fewer than two postings, **or** total debits ≠ total credits | R1, R2 |
| `InvalidAmount` | any posting amount `cents <= 0` | R10 (ADR 0001) |
| `UnknownAccount` | a posting names an account never opened | R2 |

**Universal post-condition on every failure above: no balance moves and no history row is appended.** This is the interface's strongest guarantee and the one AC2 buys.

### IF-2 — `Ledger` → `LedgerAccount` (mutation; module-internal "friend") · owned by **C4**
`LedgerAccount._apply(direction: Direction, amount: Money) -> None`. Single-underscore, same-module, **not exported** by C7. Its precondition is that the *whole entry* is already valid; it performs no validation of its own and must not be reachable from a validated path that could still fail. Direction is converted to a signed delta here and nowhere else.
*Residual risk:* privacy is by convention, not by name-mangling — see RR-1.

### IF-3 — `Ledger` → `TrialBalance` (report construction; one-way) · owned by **C6**
`Ledger` constructs `TrialBalanceRow(account: str, kind: str, debit: Money, credit: Money)` and `TrialBalance(rows: tuple[...], currency: str)`. **The dependency is one-directional by contract**: `trial_balance.py` imports only `dataclasses` and `.money`. `kind` crosses this boundary as `AccountKind.value` (a `str`), not as the enum — that is what keeps C6 free of any import of C3 (D5). Consequently **ordering is the sender's responsibility**: `TrialBalance` never sorts and could not, having no access to `AccountKind`.

### IF-4 — `ledger.py` → `account.py` (the import boundary) · owned by **C3**, asserted by **C8**
Exactly one name may cross: `InvalidAmount`. Not `Account`, not `InsufficientFunds`. This is a *mechanically enforced* interface — `test_ledger_does_not_touch_account` AST-walks the module and asserts the imported set equals `{"InvalidAmount"}`, so the boundary fails a test rather than a code review. Rationale in D2/D7.

### IF-5 — All components → `Money` (arithmetic and currency) · owned by **C1**
`Money.__add__`/`__sub__` raise on currency mismatch. Ledger code relies on this *never firing* inside `_apply` — see NFR-1. `Money` is frozen and treated as a value type everywhere.

### IF-6 — Package facade → external caller · owned by **C7**
`__all__` = `Account, AccountKind, Direction, DuplicateAccount, JournalEntry, Ledger, LedgerAccount, Money, Posting, TrialBalance, TrialBalanceRow, UnbalancedEntry, UnknownAccount`. `InvalidAmount` and `InsufficientFunds` are reachable at `ledger.account` but not re-exported — callers that catch them do so by module path, as `tests/test_ledger.py` does.

### IF-7 — `TrialBalance` → caller (the ADR 0002 report surface) · owned by **C6**
`.rows: tuple[TrialBalanceRow, ...]` · `.total_debits: Money` · `.total_credits: Money` · `.is_balanced: bool` · `__getitem__(str) -> Money` (signed convenience value; `KeyError` if absent) · `__str__() -> str` (announces `OUT OF BALANCE by <delta> <currency>` unprompted, silent when balanced) · `to_dict() -> dict` (carried-over prototype export, **not** one of ADR 0002's six required members — documented as such in the method docstring).

---

## 4. Data model

Entities, key fields, relationships. Money is integer minor units throughout (`CLAUDE.md`).

**`Money`** *(frozen dataclass)* — `cents: int`, `currency: str = "USD"`. May be negative by construction (required for `__sub__`).
↳ **supports:** R1, R3, R5, R10, R11

**`AccountKind`** *(Enum, declaration order == report order)* — `ASSET, LIABILITY, EQUITY, INCOME, EXPENSE`.
↳ **supports:** R6, R8

**`Direction`** *(Enum)* — `DEBIT, CREDIT`. The **only** representation of direction anywhere in the phase.
↳ **supports:** R1, R11

**`Posting`** *(frozen dataclass)* — `account: str` (name, not object reference), `direction: Direction`, `amount: Money` (strictly positive, unsigned). Relationship: resolved to a `LedgerAccount` by name at `post()` time; an unresolvable name is `UnknownAccount`.
↳ **supports:** R1, R2, R10, R11

**`JournalEntry`** *(frozen dataclass)* — `memo: str`, `postings: tuple[Posting, ...]`. **Returned, not retained**: `Ledger` holds no journal (D8). Relationship: 1 entry → *n* ≥ 2 postings → *n* distinct or repeated account names.
↳ **supports:** R1

**`LedgerAccount`** — `_name: str` (identity), `_kind: AccountKind` (immutable after opening — I11), `_currency: str` (== ledger currency), `_balance: Money` (**signed**; positive == debit balance), `_history: list[tuple[Direction, Money]]` (append-only; `history()` returns a copy). All four accessors are read-only `property` objects, so assignment raises `AttributeError`.
↳ **supports:** R1, R2, R3, R6, R8

**`Ledger`** — `currency: str`, `_accounts: dict[str, LedgerAccount]` keyed by name. Relationship: 1 ledger → *n* accounts, unique by name (`DuplicateAccount`). Insertion order of this dict is *deliberately never used* for output — see D3.
↳ **supports:** R1, R2, R3, R6, R8

**`TrialBalanceRow`** *(frozen dataclass)* — `account: str`, `kind: str`, `debit: Money`, `credit: Money`. Debit and credit are **separate fields**; exactly one is non-zero per row, derived as `max(balance,0)` / `max(-balance,0)`. This is where ADR 0001's no-parallel-sign rule is honoured at the report boundary.
↳ **supports:** R5, R11

**`TrialBalance`** *(frozen dataclass)* — `rows: tuple[TrialBalanceRow, ...]` (ordered; tuple, not list), `currency: str = "USD"`. Totals and balanced-ness are **derived properties**, not stored fields, so they cannot drift from `rows`.
↳ **supports:** R3, R5, R7, R9

**Sufficiency check.** Every operation the requirements imply is answerable from this model: *open* needs name + kind + uniqueness (`_accounts` key + `_kind`); *post* needs name resolution, per-posting direction and magnitude, and currency (`Posting` + `_accounts` + `currency`); *trial balance* needs, per account, a classification, a name, and a signed balance (`_kind`, `_name`, `_balance`) — and nothing else. Notably, the trial balance is derivable **without** replaying history, because `_balance` is maintained as the running signed sum; history exists for audit (`CONTEXT.md` → History), not for reporting.

---

## 5. Key flows

### F1 — `open_account(name, kind)` → AC1, R1, R8
1. Caller calls **C3** `Ledger.open_account("Cash", AccountKind.ASSET)`.
2. **C3** validates in order: `name` is a non-empty `str` (else `ValueError`) → `kind` is an `AccountKind` **member** (else `TypeError`) → `name` not already in `_accounts` (else `DuplicateAccount`).
3. **C3** constructs **C4** `LedgerAccount(name, kind, self.currency)` — the account inherits the ledger's currency; it is not a parameter (D6).
4. **C3** inserts into `_accounts` and returns the account.

The `TypeError` check in step 2 is the load-bearing one: it converts `open_account("Cash", "asset")` from a silent mis-sort (or a bare `KeyError` thrown much later, from inside `trial_balance()`) into a loud failure **at the call site that made the mistake**. It is the direct analogue of ADR 0001's "failures surface at the call site, not three postings later".

### F2 — `post(memo, postings)` → AC1, AC2, R1, R2, R10, R11
1. Caller calls **C3** `Ledger.post("owner investment", [Posting("Cash", DEBIT, Money(10_000)), Posting("Owner's Equity", CREDIT, Money(10_000))])`.
2. `postings` is materialized to a `tuple` — a one-line but load-bearing step, since a `Sequence` that is a generator would be exhausted by the validation passes and the apply loop would silently do nothing.
3. **Validation phase — five passes, all completing before any mutation:**
   a. `len(postings) >= 2`, else `UnbalancedEntry` (a single posting cannot balance against anything);
   b. **every** posting's `amount.cents > 0`, else `InvalidAmount` — ADR 0001 upheld at the ledger boundary; the loop covers all postings, not just the first;
   c. every named account is open, else `UnknownAccount`;
   d. every posting's currency matches the ledger's, else `ValueError`;
   e. `sum(debits) == sum(credits)` in raw `int` cents, else `UnbalancedEntry`.
4. **Apply phase:** for each posting, **C3** calls **C4** `_apply` (IF-2), which converts `Direction` to a signed delta, adds it to `_balance`, and appends `(direction, amount)` to history.
5. **C3** returns a `JournalEntry(memo, postings)`. It is **not** stored (D8).

The single structural fact that makes AC2 true: **step 4 cannot raise.** Every precondition of `_apply` was established in step 3 — currencies already match, so `Money.__add__`'s `_same_currency` check cannot fire; `list.append` does not fail. There is therefore no partially-applied state to roll back, and no rollback code to get wrong. `test_unbalanced_entry_leaves_no_partial_state` pins this by choosing an entry whose *first* posting would have been perfectly valid alone.

### F3 — `trial_balance()` → AC3, R3, R5, R6, R9
1. Caller calls **C3** `Ledger.trial_balance()`.
2. **C3** builds `kind_order = {kind: index for index, kind in enumerate(AccountKind)}` — derived from the enum's declaration order **programmatically**, so no second ordering list exists to drift out of sync (D3).
3. **C3** sorts `_accounts.values()` by the composite key `(kind_order[a.kind], a.name)` — a **total** order, so the output is deterministic for any input and independent of dict insertion order.
4. **C3** maps each account to a **C6** `TrialBalanceRow`, splitting the signed balance into `debit = max(cents, 0)` and `credit = max(-cents, 0)`.
5. **C3** returns `TrialBalance(rows=..., currency=...)`. Totals and `is_balanced` are computed lazily by **C6** on access.

`sum(debit − credit) == 0` (AC3) is not enforced here — it is *inherited*: every successful `post()` moved equal debit and credit cents, so the signed balances sum to zero by construction, and the debit/credit split of step 4 is sign-preserving. The trial balance **reports** the invariant; `post()` **maintains** it.

### F4 — `str(trial_balance)` → AC3, R7
`__str__` (**C6**) computes a column width against the longest account name **and** `len("TOTAL")` — which is why an empty ledger renders instead of raising on `max(())` — emits header, rows (suppressing zero columns), a totals line, and, **only if `is_balanced` is false**, an unprompted `OUT OF BALANCE by <delta> <currency>` line. No caller-side check exists or is needed; that is LA4 realized. Note that `post()` cannot itself produce an unbalanced `TrialBalance`, so this path is exercised by constructing the report shape directly — a consequence of the design, not a gap in it.

---

## 6. Design decisions embodied (with alternatives and kill triggers)

### D1 — An account's kind is supplied at `open_account` and owned by `Ledger`
**Requires:** ADR 0002 Consequences — *"Report order depends on account classification, so `Ledger` must know each account's kind. This is a real prerequisite, not a detail"*; and *"SEI-9 must also settle where an account's kind comes from."* → R8
**Decision:** `kind: AccountKind` is a **required positional argument** to `open_account`, stored on `LedgerAccount`, exposed read-only, and immutable for the account's lifetime (I11).
**Alternatives rejected:**
- *Add a kind field to `Account`* — violates AC4 (`Account` is frozen for this ticket) and pushes a reporting concern into a class whose contract is a single owner's balance.
- *A static `ACCOUNT_KINDS` name→kind map, as the prototype used* — ADR 0002 states outright this was **scaffolding, not a proposal**. It couples classification to a fixed set of account names, cannot classify a name it has never seen, and pushes the failure to `trial_balance()` as a `KeyError` far from the mistake.
- *Infer kind from the name* (heuristics on "Cash", "Expense", …) — the exact class of silently-wrong-but-plausible output that ADR 0002's finding 1 rejects.
- *Optional kind with a default* — a default classification is a guess that sorts confidently and wrongly; requiring it makes the prerequisite visible at the only moment the caller actually knows the answer.
**Kill trigger:** an ADR grants `Account` a classification of its own, **or** a requirement appears for an account whose classification legitimately changes over time (in which case classification becomes a dated attribute and `trial_balance()` needs an as-of date).

### D2 — `Ledger` uses its own `LedgerAccount`; it does not reuse or import `Account`
**Requires:** AC4 / R4; ADR 0001's rule that direction is carried by the operation.
**Decision:** `LedgerAccount` is a distinct type with a **signed** balance and no non-negativity guard. `ledger.py` imports nothing from `account.py` but `InvalidAmount` (IF-4), enforced by an AST test.
**Why it must be so:** `Account.withdraw` raises `InsufficientFunds` when `amount.cents > balance.cents`. Crediting an equity or liability account from a zero balance — the very first thing any double-entry book does — would be refused as an overdraft. Reusing `Account` therefore forces one of two unacceptable outcomes: **change `Account`** (violates AC4 and widens the blast radius of ADR 0001's settled semantics), or **work around its guard** (pre-seed balances, or express credits as negative deposits — precisely the signed-amount reintroduction ADR 0001 exists to prevent, and which ADR 0001 names for SEI-9 by ticket number). `Account` models a customer account where overdraft is an error; `LedgerAccount` models a chart-of-accounts line where a credit balance is normal. They are different concepts that happen to share a shape.
**Alternatives rejected:** *subclass `Account` and override the guard* (inherits `_balance` semantics that are wrong here, and Liskov-violates its own base); *add a `permit_negative` flag to `Account`* (touches a frozen file to add a mode that exists solely for another module's benefit).
**Kill trigger:** an ADR lifts AC4 **and** re-specifies `Account` with a signed balance and a classification — at which point the two types should collapse into one, and `LedgerAccount` should be deleted rather than kept in parallel.

### D3 — Report order is derived from `AccountKind`'s declaration order, with a name tie-break
**Requires:** ADR 0002 — *"rows are ordered by classification, never by posting order"* (LA3); `CONTEXT.md` → Report order. → R6
**Decision:** `kind_order` is built by `enumerate(AccountKind)`; the sort key is `(kind_order[kind], name)`.
**Alternatives rejected:**
- *A separate `REPORT_ORDER = [ASSET, LIABILITY, ...]` list* — a second source of truth that drifts the day a sixth kind is added to the enum and not to the list. `enumerate` makes drift impossible by construction; the enum's docstring records that its declaration order is load-bearing.
- *Sort on `kind.value` (the string)* — alphabetical order is `asset, equity, expense, income, liability`, which is **wrong** and looks fine.
- *Dict insertion order* — ADR 0002 finding 1 in full: a dict does not lose ordering, it silently hands back **posting** order, which renders as a plausible-looking but incorrect trial balance.
- *No tie-break within a kind* — Python's sort is stable, so ties would fall back to insertion order, i.e. posting order leaking in through the side door for every book with two assets. The name tie-break makes the order **total** and therefore deterministic; `test_report_order_ties_broken_alphabetically_within_kind` opens accounts in reverse-alphabetical order specifically to catch its removal.
**Kill trigger:** KT-A3 — report order must become configurable or jurisdiction-dependent, at which point ordering moves out of `Ledger` into an explicit chart-of-accounts configuration.

### D4 — Atomicity by validate-before-mutate, not by rollback
**Requires:** AC2 / R2; `CONTEXT.md` → Posting (*"either succeeds completely or does not happen at all"*); ADR 0001 (*"validation happens before any other check and before any state change"*). → I3
**Decision:** all five validation passes complete before the apply loop begins; the apply loop is provably non-raising (F2 step 4).
**Alternatives rejected:**
- *Apply-then-rollback on failure* — history is **append-only** (`CONTEXT.md` → History); "rolling back" a history append either violates that invariant or requires a compensating entry, which is a `Reversal`, which ADR 0001 explicitly defers to SEI-12. Rollback code is also the classic thing that is never tested and therefore never works.
- *Copy-on-write of the whole `_accounts` dict, swapped on success* — heavier, and it breaks object identity for accounts already handed out by `accounts()`; `test_duplicate_account_rejected_without_mutating_state` asserts `cash_after is cash_before`.
- *A transaction/context-manager abstraction* — machinery with no second client, on a single-process in-memory aggregate.
**Note on validator ordering:** the order *among* the five passes is **not** load-bearing for state safety — nothing mutates in any of them, so any order yields the same all-or-nothing guarantee. Only "all validation before any mutation" is load-bearing. (ADR 0001's before-the-funds-check rule has no analogue here: `Ledger` has no funds check, because `LedgerAccount` has no non-negativity guard, per D2.) The chosen order simply reports the most fundamental error first: an entry too short to balance, then an amount that is not money you can post, then a name that does not exist, then a currency that does not belong, and only then the arithmetic.
**Kill trigger:** a validation rule appears that cannot be evaluated without mutating (e.g. a cross-entry constraint needing a provisional write), or the ledger becomes concurrently accessed — either forces a real transaction boundary.

### D5 — `trial_balance.py` stays pure; `kind` crosses the boundary as `str`
**Requires:** ADR 0002 — lift the prototype's shapes as-is; *"pure and I/O-free precisely so it can be"*. → R9, I8
**Decision:** `trial_balance.py` imports only `dataclasses` and `.money`. `TrialBalanceRow.kind` is a `str` (`AccountKind.value`).
**Trade-off accepted:** the report loses the enum type, so a consumer wanting to group rows by kind programmatically must compare strings. This is the price of the no-back-import rule, and it is the correct side to pay on: `TrialBalance` never needs to *order* by kind, because ordering is the sender's job (IF-3).
**Alternatives rejected:** *import `AccountKind` into `trial_balance.py`* (creates the import cycle ADR 0002's purity clause forbids, and makes the module unliftable); *move `AccountKind` into a third shared module* (a real option, but it invents a module the ADRs do not call for and would change the `__init__` surface — see OQ-1, deliberately left as an open question rather than decided here).
**Kill trigger:** a second consumer of `TrialBalanceRow` needs typed kind comparison, which makes the shared-module option earn its keep.

### D6 — Single-currency ledger; mismatched currency is a `ValueError`
**Requires:** spec out-of-scope (*"Multi-currency ledgers — single-currency; mismatched currency is a `ValueError`"*); `Money._same_currency`. → R2
**Decision:** `Ledger(currency=...)` fixes the currency; every `LedgerAccount` inherits it; every posting must match it; `TrialBalance` carries it for rendering and for totals.
**Alternatives rejected:** *per-account currency* — makes "debits equal credits" undefined without an FX rate, which is a whole domain the phase does not have.
**Kill trigger:** a multi-currency requirement — which reopens what "balanced" means, not just this check.

### D7 — `InvalidAmount` is shared with `account.py`; it is the single permitted import
**Requires:** ADR 0001 (`InvalidAmount(ValueError)` is *the* name for a non-positive posting amount); AC4 / R4. → IF-4
**Decision:** import the exception type, never the class. The positivity check itself is re-implemented locally in `post()` rather than borrowing `account._require_positive`, so `Ledger` depends on `account.py` for **meaning** only, not for behaviour.
**Alternatives rejected:** *a second `LedgerInvalidAmount`* — two names for one condition, and callers catching one miss the other; *move `InvalidAmount` to `money.py` or a new `errors.py`* — touches a file AC4 freezes.
**Kill trigger:** AC4 is lifted, at which point `InvalidAmount` should move to a shared location and IF-4's AST assertion should be retired with it.

### D8 — `Ledger` stores no journal
**Requires:** spec out-of-scope (*"Persistence or a journal log — `post()` returns the `JournalEntry`; `Ledger` stores no journal"*). → R1
**Decision:** `post()` returns the entry; the caller retains it if it wants it. Per-account history remains the audit trail (`CONTEXT.md` → History).
**Consequence, stated plainly:** an entry cannot be retrieved by memo, and per-account history rows carry no back-reference to the entry that produced them, so the two legs of a posting cannot be re-associated after the fact. This is a real limitation the phase accepts.
**Kill trigger:** any requirement to query, list, or reverse entries — notably **SEI-12 (reversal)**, which will very likely need entry identity and should be treated as the trigger to add a journal rather than bolting identity onto history rows.

### Recorded assumptions (not ADR-covered; reversible)
- **AS-1** — Fewer than two postings raises `UnbalancedEntry` rather than a dedicated error, on the reading that a lone posting is unbalanced *by construction*. Documented in the exception's own docstring. Reversible: adding a narrower subclass would not break `except UnbalancedEntry`.
- **AS-2** — Ledger-specific failures are named domain exceptions (`UnbalancedEntry`, `UnknownAccount`, `DuplicateAccount`), all subclassing `ValueError`, following ADR 0001's ratified reasoning for `InvalidAmount` (specific to catch, compatible with `except ValueError`) and the existing `InsufficientFunds` precedent.
- **AS-3** — `to_dict()` is carried over from the prototype under ADR 0002's "lift largely as-is" instruction and is documented as **not** part of the required six-member surface. It is retained rather than deleted because it has a test; removing it would reduce coverage for no requirement.

---

## 7. Invariants and NFR mechanisms

### Invariants (I1–I11 as locked by the spec, each with the mechanism that holds it)

| # | Invariant | Held by | Source |
|---|---|---|---|
| I1 | No posting accepts `cents <= 0` | `post()` validation pass (b), over **every** posting | ADR 0001 |
| I2 | Direction lives in the operation, never the sign | `Direction` enum on `Posting`; sign introduced only inside `_apply` and only as an internal delta | ADR 0001 |
| I3 | All-or-nothing postings | Validate-before-mutate + non-raising apply loop (D4) | AC2 |
| I4 | History is append-only; `history()` returns a copy | `list.append` only; `history()` returns `list(self._history)` | `CONTEXT.md` |
| I5 | Debits equal credits after every `post()`; signed row sum is zero | Validation pass (e) + sign-preserving debit/credit split | AC1, AC3 |
| I6 | Report order is a function of classification alone, deterministic | `enumerate(AccountKind)` + total sort key (D3) | ADR 0002 |
| I7 | Out-of-balance is never opt-in | `__str__` emits the alarm unconditionally when unbalanced | ADR 0002 |
| I8 | `trial_balance.py` stays pure and liftable | No import of `ledger`; only `dataclasses` + `.money` (D5) | ADR 0002 |
| I9 | `Account` and `Money` frozen | IF-4 AST test + `git diff` against base | AC4 |
| I10 | `CONTEXT.md` is a glossary — meanings, never mechanisms | Editorial; no code identifiers in the folded terms | `CONTEXT.md` preamble |
| I11 | Classification is immutable after opening | `kind` is a read-only `property`; no setter, no rebind path | ADR 0002 (I6 depends on it) |

### NFR mechanisms

**NFR-1 — Atomicity (the phase's headline non-functional property).** Mechanism, not assertion: the apply loop is unreachable until all five validators pass, and it **cannot raise** — `Money.__add__`'s only failure mode is a currency mismatch, which validation pass (d) has already excluded, and `list.append` does not fail. There is thus no failure window between the first and last posting of an entry. Verified behaviourally by `test_unbalanced_entry_leaves_no_partial_state`, whose entry is constructed so that its first posting alone would have been valid — a bug that applied postings one at a time would pass every other test in the suite and fail this one.

**NFR-2 — Numeric exactness.** All arithmetic is `int` cents (`CLAUDE.md`: money is always integer minor units, never floats). Balance comparison, totals, and the balanced check compare `int` to `int`. The **only** float in the phase is `cents / 100` inside `Money.__str__` and `TrialBalance._fmt` — presentation only, downstream of every decision, so no rounding artefact can reach a balance or a balanced/unbalanced verdict.

**NFR-3 — Tamper resistance / encapsulation.** `Money`, `Posting`, `JournalEntry`, `TrialBalanceRow`, `TrialBalance` are `frozen` dataclasses. `LedgerAccount` exposes `name`, `kind`, `currency`, `balance` as read-only properties (assignment raises `AttributeError`) and hands back a **copy** from `history()`. Net effect: nothing reachable through the documented public surface can reclassify an account after opening, rewrite history, or move a balance behind `post()`'s back. Pinned by `test_ledger_account_public_surface_cannot_break_invariants`.

**NFR-4 — Boundary enforcement that survives refactoring.** The `ledger.py`↛`account.py` rule (IF-4) is enforced by an AST walk in the test suite, not by convention or review, because it is a rule with **no runtime symptom** until the day someone reintroduces `Account` and an equity credit starts raising `InsufficientFunds` in production. Structural invariants need structural tests.

**NFR-5 — Loud, early, local failure.** `TypeError` on a non-`AccountKind` at `open_account` (F1 step 2), `UnknownAccount` on a mistyped name, `DuplicateAccount` on a re-open. Each converts a defect that would otherwise surface as a wrong-looking-but-plausible report into an exception at the call site that made the mistake — the same principle ADR 0001 used to reject silent zero-postings.

**NFR-6 — Determinism.** `trial_balance()` is a pure function of ledger state: same accounts + same balances ⇒ byte-identical rows and byte-identical `__str__`, regardless of the order accounts were opened or posted to. Guaranteed by the total sort key (D3) and by totals being derived properties rather than stored fields.

**NFR-7 — Performance and scale (stated with its ceiling).** `post()` is O(p) in postings per entry with O(1) dict lookups; `trial_balance()` is O(a log a) in accounts, dominated by the sort. State is a single in-memory dict in a single process: **no persistence, no concurrency control, no multi-process safety.** These are not oversights — persistence is explicitly out of scope — but they are the ceiling, and anything beyond a single in-process book is a new phase, not a tuning exercise.

**NFR-8 — Validation gate.** `pytest -q` (`CLAUDE.md`), 43 passing at HEAD, with `git diff <base> -- src/ledger/account.py src/ledger/money.py tests/test_account.py tests/test_money.py` empty as the mechanical AC4 check. Branch policy: feature branch, PR, human merges.

### Residual risks

- **RR-1** — `LedgerAccount._apply` is private by convention only (single underscore, no name-mangling). A caller who reaches through `ledger.accounts()[0]._apply(...)` can push the book out of balance, bypassing every validator. Accepted: name-mangling would not stop a determined caller either, and the design's answer to an out-of-balance book is that `TrialBalance.__str__` **says so unprompted** (I7) — the detection path exists precisely because the prevention path is not airtight.
- **RR-2** — `accounts()` returns the live `LedgerAccount` objects, not copies. Read-only properties (NFR-3) make this safe for the documented surface; RR-1 is the same hole seen from the other side.
- **RR-3** — Per D8, no journal is retained, so the two legs of an entry cannot be re-associated after the fact. This will most likely be the first thing SEI-12 (reversal) needs.
- **RR-4** — ADR 0002's "Not yet promoted into `CONTEXT.md`" note is now stale, the fold-in having landed. Deliberate: ADRs are locked records and are not rewritten; the fold-in is recorded in `CONTEXT.md`, which is the canonical glossary.

---

## 8. Requirements → component allocation

Every acceptance criterion is allocated to at least one owning component and at least one mechanical check.

| Req | Statement | Owning component(s) | Mechanism | Verified by |
|---|---|---|---|---|
| **AC1** | `Ledger` can open named accounts and post balanced entries | **C3**, **C4**, **C5** | F1 + F2; `open_account` / `post`; `UnbalancedEntry` on debits≠credits and on <2 postings | `test_post_balanced_entry_moves_both_balances`, `test_fewer_than_two_postings_rejected_without_mutating_state`, `test_open_account_rejects_empty_name`, `test_open_account_rejects_kind_that_is_not_an_accountkind`, `test_duplicate_account_rejected_without_mutating_state` |
| **AC2** | An unbalanced posting is rejected and leaves no partial state | **C3** (validators), **C4** (`_apply` precondition) | D4 validate-before-mutate; NFR-1 non-raising apply loop; I3 | `test_unbalanced_entry_leaves_no_partial_state`, `test_unknown_account_rejected_without_mutating_state`, `test_currency_mismatch_rejected_without_mutating_state`, `test_non_positive_amount_rejected[0,-500]`, `test_non_positive_amount_rejected_when_not_first_posting` |
| **AC3** | `trial_balance()` returns per-account balances summing to zero | **C3** (F3 ordering + split), **C6** (shape), **C4** (signed balance) | I5 inherited from `post()`; ADR 0002 surface; D3 ordering; I7 alarm | `test_trial_balance_sums_to_zero`, `test_trial_balance_returns_object_with_required_surface`, `test_report_order_is_classification_not_posting_order`, `test_report_order_ties_broken_alphabetically_within_kind`, `test_str_announces_out_of_balance_unprompted`, `test_trial_balance_rows_is_a_tuple`, `test_str_renders_with_no_rows`, `test_to_dict_has_exact_shape` |
| **AC4** | Existing `Account` and `Money` behaviour is unchanged | **C1**, **C2** (frozen), **C3**/**C4** (D2 — the design that makes non-reuse possible), **C7** | IF-4 single-import boundary; `LedgerAccount` instead of `Account`; frozen-file diff | `test_ledger_does_not_touch_account` (AST), `git diff <base> -- account.py money.py test_account.py test_money.py` empty, full `test_account.py`/`test_money.py` suites |

Fine-grained spec requirements, same allocation:

| Req | Component | Req | Component |
|---|---|---|---|
| R1 named accounts / balanced postings | C3, C4, C5 | R9 lifted module stays pure | C6 (D5) |
| R2 atomic rejection | C3 (D4) | R10 positive amounts at the boundary | C3 + `InvalidAmount` from C2 (D7) |
| R3 trial balance sums to zero | C3, C4, C6 | R11 no signed amount as direction | C5 (`Direction`), C6 (separate debit/credit fields) |
| R4 `Account`/`Money` untouched | C1, C2, IF-4 | R12 `CONTEXT.md` fold-in | C9 |
| R5 `TrialBalance` full surface | C6 (IF-7) | R13 docstring paths resolve | C9 |
| R6 report order = classification | C3, C5 (D3) | R14 required test coverage | C8 |
| R7 `__str__` unprompted alarm | C6 | R15 `pytest -q` green | C8 (NFR-8) |
| R8 kind owned by `Ledger` | C3, C4, C5 (D1) | | |

---

## 9. Decomposition map

The phase has a **single subphase, `a`**, and this architecture maps to it whole. That is the right decomposition here, not a shortcut:

- **C3, C4, C5 are one module and one cohesive unit.** `Ledger`, `LedgerAccount`, and the vocabulary types are mutually dependent (the aggregate constructs the account; the account's `kind` is an enum whose declaration order the aggregate reads; `post()` consumes `Posting` and returns `JournalEntry`). Splitting them across subphases would create a cross-subphase interface at the friend boundary IF-2 — the one boundary that carries the atomicity precondition and is therefore the worst possible seam to make a hand-off.
- **C6 is separable and already separated.** `trial_balance.py` has exactly one inbound edge (IF-3, construction by `Ledger`) and no outbound edge into the ledger. It was lifted whole from the prototype and could have been landed first. ADR 0002's Option 4 sanctions exactly that sequencing — rows first, object later — but since the object is what ships, the sequencing permission is moot and the two land together.
- **C9 (docs) and C8 (tests) accompany their components**, per `CLAUDE.md` ("every behaviour change needs a test in `tests/`").
- **No component is split across subphases.** Nothing needs flagging.

**Build ordering within subphase `a`** (should the code ever be rebuilt from this document rather than verified against it): C6 first (pure, no ledger dependency, independently testable) → C5 → C4 → C3 → C7 → C9. C1/C2 are read-only inputs throughout.

---

## 10. Open questions and honest hand-off

None of the following blocks the phase; all are recorded so the auditor sees them named rather than discovering them.

- **OQ-1 — Should `AccountKind` live in a shared module?** D5 keeps `TrialBalanceRow.kind` a `str` to preserve `trial_balance.py`'s purity. A third module holding `AccountKind` (and possibly `Direction`) would let the row carry the enum without a back-import. The ADRs neither require nor forbid it, and it would change `__init__.py`'s import graph. **Deliberately not decided here** — it is a refinement with no current requirement, and inventing a module the approach does not call for is exactly the failure mode this role guards against. Trigger to revisit: a second consumer of `TrialBalanceRow` needing typed kind comparison.
- **OQ-2 — Entry identity for reversal.** SEI-12 (reversal) will need to name the entry being reversed. D8 stores no journal, and history rows carry no entry reference. This is a genuine gap in the current data model that a future phase must close; flagging it now is cheaper than discovering it at SEI-12's design gate.
- **OQ-3 — Two accounts, one entry, same name.** `post()` permits the same account to appear in multiple postings of one entry; each is applied in sequence and the entry still balances. Nothing in the ADRs, `CONTEXT.md`, or the spec addresses whether this is intended. The current behaviour is defensible (a compound entry splitting one side across several lines is ordinary bookkeeping) but is **not covered by a test**. Recorded as an observation for the auditor, not a change.
- **OQ-4 — `to_dict()`'s status.** Carried over from the prototype under ADR 0002's lift instruction (AS-3) and documented as outside the required six-member surface. If the auditor reads ADR 0002's surface list as exhaustive rather than minimal, this is the item to challenge.
- **Process note (disclosed, not excused).** The Ruflo learning protocol prescribed for this role — `memory_search` in namespace `patterns` before designing, `memory_store` plus trajectory open/close after — **could not be executed**: no `mcp__ruflo__*` tool (nor `ToolSearch`) is present in this agent's available toolset for this invocation. The design was therefore grounded solely on the repository artifacts enumerated in the header. The orchestrator may want to route the memory-store step separately, or re-spawn this state with the MCP tools attached if the trajectory record is required for the run.