# SPEC — SEI-9 / phase `ledger-core` / subphase `a`

**Ticket:** SEI-9 — add a `Ledger` aggregate enforcing double-entry across accounts
**Phase:** `ledger-core` · **Subphase:** `a` (the only subphase; this spec is the whole of SEI-9)
**Target repo:** `C:\Users\red\dev\symphony-workspaces\SEI-9` · **Base:** `5c28f22` · **HEAD:** `657aacf`
**Binding, non-re-openable inputs:** ADR 0001 (ACCEPTED), ADR 0002 (ACCEPTED, explicitly binding on SEI-9), `.build-pipeline/artifacts/architecture-ledger-core.md` (LOCKED, audit-passed), `CONTEXT.md`, `CLAUDE.md`.
**Sources consumed for this spec:** the two ADRs, the locked architecture, `CONTEXT.md`, `CLAUDE.md`, `pyproject.toml`, `src/ledger/{__init__,account,money,ledger,trial_balance}.py`, `tests/test_{account,money,ledger,trial_balance}.py`, and read-only `git`/`grep` over the worktree.

**Standing fact this spec is written against.** The implementation **already exists at HEAD**. `pytest -q` reports **43 passed** as of `657aacf`. This spec's job is therefore *not* to commission a build. It is to state, falsifiably, what must be true — so that each requirement can be discharged by **verification with no edit** (`[VERIFY]`) or by a **named, bounded change** (`[CHANGE]`).

> **Tag semantics — binding on BUILD.**
> `[VERIFY]` — expected already satisfied at HEAD. The builder confirms it by the stated mechanical check and records the evidence. **Making no edit is the correct outcome.** A rewrite, reformat, rename, or "improvement" of a `[VERIFY]`-conformant artifact is a spec violation, not a courtesy.
> `[CHANGE]` — a real, currently-open gap. Exactly one requirement in this spec carries this tag (**R16**), and its blast radius is bounded to a single test file.

This spec conforms to the locked architecture and does **not** re-decide it. Requirement numbering is deliberately compatible with the architecture's §8 allocation table (which cites R1–R15); the one new requirement is appended as **R16**.

---

## 1. Scope

### 1.1 In scope

| # | Item | Discharged by |
|---|---|---|
| S1 | Verification of `src/ledger/ledger.py` and `src/ledger/trial_balance.py` against AC1–AC4 and ADR 0002's binding return surface, including both load-bearing constraints (classification order; unprompted out-of-balance alarm). | R1–R11 `[VERIFY]` |
| S2 | Verification that the two carried documentation obligations landed at `657aacf` and are still intact. | R12, R13 `[VERIFY]` |
| S3 | Verification that the ticket's non-negotiable test list and `pytest -q` gate hold. | R14, R15 `[VERIFY]` |
| S4 | Closing architecture **OQ-3** (same account twice in one entry) with exactly one new characterisation test. | R16 `[CHANGE]` |
| S5 | Execution and verbatim capture of the two mechanical gates the architecture auditor could not run (no shell): `pytest -q` and the AC4 frozen-file `git diff`. | G1, G2 (§5); carried item **W2** |
| S6 | Recording the authoritative AC→requirement mapping, superseding the architecture's §1 summary-line nit. | §4; carried item **W1** |

### 1.2 Out of scope

Full list with rationale in §7. In one line: no production-source change of any kind, no ADR or architecture amendment, no reversal, no persistence, no multi-currency, no `__all__` broadening, and no touching of `Account`/`Money` or their tests.

---

## 2. Requirements

Each requirement is stated so a reader can decide mechanically whether it holds. Every one carries a tag and a source. Requirement→component allocation is the locked architecture's §8 and is not restated here except where this spec adds a check.

### 2.1 Domain behaviour (AC1, AC2, AC3, AC4)

**R1 `[VERIFY]` — Named accounts and balanced postings.**
`Ledger` exposes `open_account(name: str, kind: AccountKind) -> LedgerAccount`, `accounts() -> list[LedgerAccount]`, `post(memo: str, postings: Sequence[Posting]) -> JournalEntry`, and `trial_balance() -> TrialBalance`, with `Ledger(currency: str = "USD")`. `post()` accepts an entry of **two or more** postings whose total debits equal total credits and applies **every** posting to its named account, returning a `JournalEntry` carrying the memo and the postings as a `tuple`.
*Source:* AC1; architecture IF-1, F1, F2. *Observed at HEAD:* `src/ledger/ledger.py:138,159,162,217`.

**R2 `[VERIFY]` — Atomic rejection (validate-before-mutate, no rollback).**
`post()` completes **all five** validation passes — (a) `len(postings) >= 2`; (b) every `amount.cents > 0`; (c) every named account open; (d) every posting currency == ledger currency; (e) `sum(debits) == sum(credits)` in `int` cents — **before** the apply loop begins. On any failure, **no balance moves and no history row is appended**, on **any** account. The apply loop is unreachable until all five pass and must contain no operation that can raise (architecture NFR-1).
*Source:* AC2; `CONTEXT.md` → Posting; ADR 0001 Consequences; architecture D4, I3. *Observed at HEAD:* `src/ledger/ledger.py:178–213`.

**R3 `[VERIFY]` — Trial balance sums to zero.**
`Ledger.trial_balance()` returns rows whose signed sum `sum(r.debit.cents - r.credit.cents for r in tb.rows)` is exactly `0`, with `tb.total_debits == tb.total_credits` and `tb.is_balanced is True`, for any ledger state reachable through `post()` alone. All arithmetic is `int` cents; no float participates in any balance or balanced/unbalanced verdict.
*Source:* AC3; `CLAUDE.md` (integer minor units); architecture I5, NFR-2, F3.

**R4 `[VERIFY]` — `Account` and `Money` untouched.**
`src/ledger/account.py`, `src/ledger/money.py`, `tests/test_account.py`, `tests/test_money.py` are **byte-identical to base `5c28f22`**. `src/ledger/ledger.py` imports from `.account` **exactly** the name `InvalidAmount` — never `Account`, never `InsufficientFunds` — and this is asserted structurally by an AST walk in the test suite, not by review.
*Source:* AC4; architecture D2, D7, IF-4, I9. *Observed at HEAD:* `src/ledger/ledger.py:33`; `tests/test_ledger.py:122–131`.

### 2.2 ADR 0002 — the binding return shape

**R5 `[VERIFY]` — `TrialBalance` object, full required surface.**
`trial_balance()` returns a `TrialBalance` — **not** `dict[str, Money]`, **not** a bare `list[TrialBalanceRow]` — exposing all six ADR-required members: `.rows` (a `tuple`), `.total_debits: Money`, `.total_credits: Money`, `.is_balanced: bool`, `__getitem__(name) -> Money` (signed convenience value; `KeyError` when absent), and `__str__`. Each row carries account name, kind, and **debit and credit in separate fields**. Totals and `is_balanced` are **derived properties**, not stored fields, so they cannot drift from `rows`.
*Source:* ADR 0002 → Decision / Required surface; architecture IF-7. *Observed at HEAD:* `src/ledger/trial_balance.py:27–94`.

**R6 `[VERIFY]` — Report order is classification order (load-bearing).**
`.rows` are ordered by classification in the sequence asset, liability, equity, income, expense — **never** by posting or dict-insertion order. Ordering is derived **programmatically** from `AccountKind`'s declaration order (`enumerate(AccountKind)`), so no second ordering list exists that could drift. Ties within a kind resolve by account name, making the order **total** and therefore deterministic.
*Source:* ADR 0002 ("rows are ordered by classification, never by posting order"), finding 1; `CONTEXT.md` → Report order; architecture D3, I6, NFR-6. *Observed at HEAD:* `src/ledger/ledger.py:219–222`.

**R7 `[VERIFY]` — `__str__` announces out-of-balance unprompted (load-bearing).**
`str(tb)` states the out-of-balance condition **without the caller asking** — the literal form `OUT OF BALANCE by <delta> <currency>` — and says nothing about it when the book balances. There is no flag, no argument, and no caller-side check that enables it. `str(TrialBalance(rows=()))` renders rather than raising.
*Source:* ADR 0002 Decision, finding 3; `CONTEXT.md` → Out of balance; architecture I7, F4. *Observed at HEAD:* `src/ledger/trial_balance.py:78–94`.

**R8 `[VERIFY]` — An account's kind is supplied at `open_account` and owned by `Ledger`.**
`kind` is a **required positional argument** to `open_account`, stored on `LedgerAccount`, exposed as a **read-only** property, and immutable for the account's lifetime. A value that is not an `AccountKind` member is refused with `TypeError` **at `open_account`** — not deferred to a mis-sort or a bare `KeyError` inside `trial_balance()`. `Account` gains no classification. The prototype's static `ACCOUNT_KINDS` map is **not** carried into `src/`.
*Source:* ADR 0002 Consequences ("Report order depends on account classification … This is a real prerequisite, not a detail"; "SEI-9 must also settle where an account's kind comes from"); architecture D1, I11, NFR-5. *Observed at HEAD:* `src/ledger/ledger.py:138–157,103–118`.

**R9 `[VERIFY]` — The lifted module stays pure and liftable.**
`src/ledger/trial_balance.py` imports **only** `dataclasses` (plus `__future__`) and `.money`. It does **not** import `ledger.py`, performs no I/O, and holds no reference to `AccountKind`; `kind` crosses the boundary as a `str` (`AccountKind.value`). Consequently ordering is the **sender's** responsibility — `TrialBalance` never sorts. The prototype's `book.py`, `tui.py`, dict/row comparison functions, `ACCOUNT_KINDS` and `report_sort_key` are not carried over as code.
*Source:* ADR 0002 ("pure and I/O-free precisely so it can be"); architecture D5, IF-3, I8. *Observed at HEAD:* `src/ledger/trial_balance.py:16–20`.

### 2.3 ADR 0001 — unsigned amounts, direction carried by the operation

**R10 `[VERIFY]` — Positive amounts enforced at the ledger boundary.**
Every posting amount is validated `cents > 0`, else `InvalidAmount` (which is a `ValueError`), with **no** state change. The check covers **every** posting in the entry, not just the first — a mutant that validates only `postings[0]` must fail the suite. The check is implemented **locally** in `post()`; `ledger.py` depends on `account.py` for the exception's *meaning* only, never for its behaviour.
*Source:* ADR 0001 Decision and "For downstream tickets → SEI-9"; architecture I1, D7. *Observed at HEAD:* `src/ledger/ledger.py:183–188`.

**R11 `[VERIFY]` — No signed amount as a second, parallel expression of direction.**
Direction is carried **only** by `Posting.direction` (a `Direction` enum). No public callable accepts a signed amount to mean a direction. Signed values exist in exactly the two places ADR 0001 permits as a *reporting/representation* concern: `LedgerAccount._balance` (internal running signed sum, converted from `Direction` inside `_apply` and nowhere else) and `TrialBalance.__getitem__`'s signed convenience return. `TrialBalanceRow` keeps `debit` and `credit` as **separate fields**; exactly one is non-zero per row.
*Source:* ADR 0001 ("Do not reintroduce signed amounts as a second, parallel way to express direction"); ADR 0002 Rationale → Consistency with ADR 0001; architecture I2, D2. *Observed at HEAD:* `src/ledger/ledger.py:53–62,122–128`; `src/ledger/trial_balance.py:27–32,52–56`.

### 2.4 Documentation obligations (discharged at `657aacf` — now verify-only)

> These two were `[CHANGE]` in the prior session's draft. Both landed in commit `657aacf`. They are re-tagged `[VERIFY]`: **confirm and record, make no edit.**

**R12 `[VERIFY]` — ADR 0002's four domain terms are folded into `CONTEXT.md`.**
`CONTEXT.md` carries a `## Trial balance` heading placed **after** `## Accounts`, and under it the four terms **Trial balance**, **Account kind / classification**, **Report order**, **Out of balance**, in the file's existing definition-list format (`**Term**` on its own line, `: definition` on the next). The two load-bearing clauses survive the fold verbatim in substance: Report order states it "is never the order postings happened to arrive in"; Out of balance states that "reporting it is never opt-in". At least one term links to `docs/decisions/0002-trial-balance-return-shape.md`, mirroring how **Amount** cites ADR 0001. The file stays a **glossary** — meanings only, no code identifiers, no mechanisms.
*Source:* ADR 0002 → Domain terms ("folded in once that PR lands, or by SEI-9 — whichever comes second"; SEI-8's PR landed at `4499e87`, so SEI-9 is second); architecture C9, I10, R12. *Observed at HEAD:* `CONTEXT.md:54–72`.

**R13 `[VERIFY]` — Every path cited in a module docstring resolves.**
No file under `src/` cites `.build-pipeline/...` or any other non-resolving path. `src/ledger/ledger.py`'s module docstring cites `docs/decisions/0001-non-positive-amounts.md` and `docs/decisions/0002-trial-balance-return-shape.md`, both of which exist; `src/ledger/trial_balance.py` cites ADR 0002, which exists.
*Source:* carried defect from the prior draft; `CONTEXT.md` preamble ("Reasoning and trade-offs live in `docs/decisions/`"); architecture C9, R13. *Observed at HEAD:* `src/ledger/ledger.py:1–20`; `grep -rn "\.build-pipeline" src/` → no matches.

### 2.5 Validation requirements (ticket-mandated, non-negotiable)

**R14 `[VERIFY]` — The three ticket-mandated tests exist and are meaningful.**
The suite contains at minimum one test each for (i) a **balanced posting**, (ii) a **rejected unbalanced posting**, (iii) the **trial balance**. Requirement (ii) is only satisfied by a test that would fail an implementation applying postings one at a time: the rejected entry's **first posting must be one that would have been valid on its own**.
*Source:* ticket validation list; `CLAUDE.md` ("every behaviour change needs a test in `tests/`"); architecture C8, R14. *Observed at HEAD:* `tests/test_ledger.py:25` (i), `:52` (ii, first posting `Cash DEBIT 1_000` is individually valid), `:91` (iii).

**R15 `[VERIFY]` — `pytest -q` passes.**
`pytest -q` exits `0` with zero `failed`, zero `error`, zero `skipped`, zero `xfail`. Baseline at `657aacf` is **43 passed**. After R16 lands the count is **44 passed**; it must never be *lower* than 43.
*Source:* ticket validation list; `CLAUDE.md` → Validation; architecture NFR-8, R15. *Gate:* G1 in §5.

### 2.6 New requirement (the only `[CHANGE]` in this spec)

**R16 `[CHANGE]` — Characterise the same-account-twice-in-one-entry behaviour.**
Architecture **OQ-3** records that `post()` permits the same account to appear in more than one posting of a single entry; each posting is applied in sequence and the entry still balances. The behaviour is **defensible** (a compound entry splitting one side across several lines is ordinary bookkeeping) and **currently untested** — so it is unpinned, and a refactor could silently change it (for example by de-duplicating postings by account name, or by resolving accounts into a `dict` keyed by name).

Close it with **exactly one** new test, under these binding constraints:

- **Location:** `tests/test_ledger.py`. No new file.
- **Count:** exactly **one** new test function. Not a parametrized family, not two functions.
- **Production source:** **zero** change. `src/` must be byte-identical before and after R16. This is a *characterisation* test — it records what the code does today; it does not request that the code do something different.
- **Other tests:** no existing test may be renamed, reordered, reworded, or otherwise modified.
- **Docstring:** must name OQ-3 and state explicitly that it pins **current, deliberate** behaviour rather than asserting a new requirement.

The test must assert, over a `Ledger` with `Cash` (`ASSET`) and `Owner's Equity` (`EQUITY`) open and a single `post()` call whose postings are `Cash DEBIT 3_000`, `Cash DEBIT 2_000`, `Owner's Equity CREDIT 5_000`:

1. the call **succeeds** and returns a `JournalEntry` whose `postings` has length `3` (postings are **not** collapsed or de-duplicated);
2. `Cash.balance == Money(5_000)` — both legs applied, in sequence;
3. `Cash.history() == [(Direction.DEBIT, Money(3_000)), (Direction.DEBIT, Money(2_000))]` — **two** history rows, in posting order (history is per-posting, not per-account-per-entry);
4. `Owner's Equity.balance == Money(-5_000)`;
5. `trial_balance().rows` has length **2** — one row **per account**, not per posting — and `sum(r.debit.cents - r.credit.cents for r in rows) == 0`.

*Source:* architecture OQ-3 (recorded as an observation, promoted here to a requirement); carried item **N1**. *Expected effect on G1:* `43 passed` → `44 passed`.

---

## 3. Invariants and the mechanism holding each

I1–I11 are locked by the architecture (§7). This table restates them with the **mechanism** that holds each and the **check** that would catch its removal. No invariant is held by convention or review alone except where explicitly noted as a residual risk.

| # | Invariant | Mechanism that holds it | Falsifying check | Source |
|---|---|---|---|---|
| I1 | No posting accepts `cents <= 0` | `post()` validation pass (b), looped over **every** posting | `test_non_positive_amount_rejected[0,-500]`, `test_non_positive_amount_rejected_when_not_first_posting` | ADR 0001 |
| I2 | Direction lives in the operation, never in the sign | `Direction` enum on `Posting`; sign introduced only inside `LedgerAccount._apply`, as an internal delta | `test_post_balanced_entry_moves_both_balances` (asserts signed balance from a `CREDIT`, unsigned amount) | ADR 0001 |
| I3 | All-or-nothing postings | Validate-before-mutate + a provably non-raising apply loop (D4/NFR-1) | `test_unbalanced_entry_leaves_no_partial_state` (first posting valid alone) | AC2 |
| I4 | History is append-only; `history()` returns a copy | `list.append` is the only mutation; `history()` returns `list(self._history)` | `test_ledger_account_public_surface_cannot_break_invariants` | `CONTEXT.md` → History |
| I5 | Debits equal credits after every `post()`; signed row sum is zero | Validation pass (e) in `int` cents + sign-preserving `max(c,0)`/`max(-c,0)` split | `test_trial_balance_sums_to_zero` | AC1, AC3 |
| I6 | Report order is a function of classification alone, and deterministic | `enumerate(AccountKind)` + total sort key `(kind_order[kind], name)` | `test_report_order_is_classification_not_posting_order`, `test_report_order_ties_broken_alphabetically_within_kind` | ADR 0002 |
| I7 | Out-of-balance is never opt-in | `__str__` emits the alarm unconditionally when `not is_balanced` | `test_str_announces_out_of_balance_unprompted` | ADR 0002 |
| I8 | `trial_balance.py` stays pure and liftable | Imports restricted to `dataclasses` + `.money`; `kind` crosses as `str` | G4 (§5) import-set check | ADR 0002 |
| I9 | `Account` and `Money` frozen for this ticket | AST import-boundary test + frozen-file `git diff` against base | `test_ledger_does_not_touch_account`; G2 (§5) | AC4 |
| I10 | `CONTEXT.md` is a glossary — meanings, never mechanisms | Editorial; no code identifiers in the folded terms | G5 (§5) read + grep | `CONTEXT.md` preamble |
| I11 | Classification is immutable after opening | `kind` is a read-only `property`; no setter, no rebind path | `test_ledger_account_public_surface_cannot_break_invariants` | ADR 0002 (I6 depends on it) |

**Accepted residual risks (from architecture RR-1/RR-2, restated so BUILD does not "fix" them).** `LedgerAccount._apply` is private by convention (single underscore, no name-mangling) and `accounts()` hands back live objects. A caller reaching through `ledger.accounts()[0]._apply(...)` can push the book out of balance. This is **accepted, not a defect**: the design's answer to an out-of-balance book is that `TrialBalance.__str__` says so unprompted (I7). Hardening this is out of scope (§7).

---

## 4. Authoritative AC → requirement → mechanical check

**This table is authoritative and supersedes the architecture §1 summary line for mapping purposes** (see carried item **W1**). The architecture's §1 sentence buckets **R8** under AC3 only; R8 is in fact **dual-serving** — `open_account(name, kind)` *is* the "open named accounts" half of AC1 (architecture F1 is titled "→ AC1, R1, R8", and IF-1's failure table cites R8 for the `open_account` `TypeError`), and it is also the prerequisite AC3's classification ordering depends on. The architecture's §2 (`C3 serves AC1 (R1) … AC3 (R3, R6, R8, R11)`) and §5 (F1) are internally consistent with the mapping below. **Do not edit the architecture** — it is LOCKED; this table is the resolution of record.

| AC | Statement | Requirements | Mechanical check (the thing that fails if the AC breaks) |
|---|---|---|---|
| **AC1** | `Ledger` can open named accounts and post balanced entries | **R1, R8** | `test_post_balanced_entry_moves_both_balances`; `test_open_account_rejects_empty_name`; `test_open_account_rejects_kind_that_is_not_an_accountkind`; `test_duplicate_account_rejected_without_mutating_state`; `test_fewer_than_two_postings_rejected_without_mutating_state`; **(new)** R16's characterisation test |
| **AC2** | An unbalanced posting is rejected and leaves no partial state | **R2, R10** | `test_unbalanced_entry_leaves_no_partial_state` (first posting individually valid — the mutant-killer); `test_unknown_account_rejected_without_mutating_state`; `test_currency_mismatch_rejected_without_mutating_state`; `test_non_positive_amount_rejected[0,-500]`; `test_non_positive_amount_rejected_when_not_first_posting` |
| **AC3** | `Ledger.trial_balance()` returns per-account balances summing to zero | **R3, R5, R6, R7, R8, R9, R11** | `test_trial_balance_sums_to_zero`; `test_trial_balance_returns_object_with_required_surface`; `test_trial_balance_rows_is_a_tuple`; `test_report_order_is_classification_not_posting_order`; `test_report_order_ties_broken_alphabetically_within_kind`; `test_str_announces_out_of_balance_unprompted`; `test_str_renders_with_no_rows`; `test_to_dict_has_exact_shape`; G4 (§5) |
| **AC4** | Existing `Account` and `Money` behaviour is unchanged | **R4** | **G2 (§5)** frozen-file `git diff` is empty; `test_ledger_does_not_touch_account` (AST import set `== {"InvalidAmount"}`); the full `tests/test_account.py` and `tests/test_money.py` suites pass unchanged |
| — | Documentation obligations | **R12, R13** | G5, G3 (§5) |
| — | Ticket validation list | **R14, R15, R16** | G1 (§5); test-name inventory |

Every AC maps to at least one requirement and at least one mechanical check; every requirement R1–R16 appears in at least one row.

---

## 5. Validation gates — exact runnable commands and pass conditions

Run from the repo root, `C:\Users\red\dev\symphony-workspaces\SEI-9`. Commands are POSIX-shell (Git Bash / WSL). **Every gate's output must be captured VERBATIM** in the BUILD completion report — a paraphrase ("tests pass") does not discharge a gate. Gates G1 and G2 were **not executed by the architecture auditor** (it had no shell); executing them and attaching their raw output is a hard obligation of BUILD/BUILD_AUDIT (carried item **W2**).

| Gate | Command | Pass condition |
|---|---|---|
| **G1** | `pytest -q` | Exit code `0`. Final line reads `44 passed` after R16 lands (`43 passed` is the pre-R16 baseline). Zero `failed`, zero `error`, zero `skipped`, zero `xfailed`, zero `warnings summary` entries introduced by this subphase. **Never fewer than 43 passed.** |
| **G2** | `git diff 5c28f22 -- src/ledger/account.py src/ledger/money.py tests/test_account.py tests/test_money.py` | **Empty output**, exit code `0`. This is the mechanical AC4 check. *(Executed read-only during SPEC at `657aacf`: empty. Must be re-executed at BUILD_AUDIT on the final tree and the raw result attached.)* |
| **G3** | `grep -rn "\.build-pipeline" src/` | **No matches** (grep exit `1`). Discharges R13's non-resolving-path clause. |
| **G4** | `grep -n "^from\|^import" src/ledger/trial_balance.py` | Exactly three lines: `from __future__ import annotations`, `from dataclasses import dataclass`, `from .money import Money`. No occurrence of `ledger` or `AccountKind`. Discharges R9 / I8. |
| **G5** | `git diff 5c28f22 HEAD -- CONTEXT.md` | Shows the added `## Trial balance` section containing all four terms, the literal strings `never the order postings happened to arrive in` and `never opt-in`, and a link to `docs/decisions/0002-trial-balance-return-shape.md`. Discharges R12. |
| **G6** | `grep -rn "^ACCOUNT_KINDS\|def report_sort_key\|class Book" src/ledger/*.py` | **No matches** (grep exit `1`). Confirms the prototype's scaffolding was not carried over as code. *(Note: `ACCOUNT_KINDS`, `report_sort_key` and `Book` **do** appear as prose in `src/ledger/trial_balance.py`'s module docstring, which explains what was dropped. That is expected and permitted; hence the anchored patterns above rather than a bare substring grep.)* |
| **G7** | `git diff --stat 5c28f22 HEAD -- src/` then, after R16, `git diff --stat HEAD~1 HEAD -- src/` | For R16's commit: **no `src/` files changed**. R16 is a test-only change; any `src/` delta in it is a spec violation. |
| **G8** | `git status --short` | No unintended modifications outside `tests/test_ledger.py` and `.build-pipeline/` artifacts. `src/`, `CONTEXT.md`, `docs/`, `CLAUDE.md`, `README.md`, `pyproject.toml` must be unmodified by this subphase's remaining work. |

**Do not run `pytest` during SPEC.** It writes `__pycache__`/`.pytest_cache`. G1 belongs to BUILD/BUILD_AUDIT.

---

## 6. Carried open items

These are carried forward explicitly. None may be silently dropped; each has a named owner state and a discharge condition.

| ID | Item | Status entering BUILD | Owner state | Discharge condition |
|---|---|---|---|---|
| **W1** | The locked architecture's §1 AC→R summary map omits **R8** from AC1's bucket, listing it only under AC3. It is a **doc nit in a LOCKED artifact**, and the architecture's own §2 and §5 (F1: "→ AC1, R1, R8") already treat R8 as dual-serving, so nothing downstream is actually mis-allocated. | **Resolved by statement, not by edit.** | SPEC (here) | §4 of this spec is the authoritative mapping: **AC1 → R1, R8** and **AC3 → R3, R5, R6, R7, R8, R9, R11**. **Do NOT edit `architecture-ledger-core.md`.** DOCUMENT may note the discrepancy; it may not amend the locked file. |
| **W2** | `pytest -q` and the AC4 frozen-file `git diff` were **not executed by the architecture auditor** (no shell available to it), so the "43 passing" and "diff empty" claims in the architecture are *inherited assertions*, not observations. | **Open.** SPEC re-ran G2 read-only (empty) but is forbidden from running `pytest`. | BUILD → BUILD_AUDIT | G1 and G2 executed on the final tree, with **verbatim** stdout/stderr and exit codes pasted into the BUILD completion report and the BUILD_AUDIT record. No paraphrase. |
| **N1** | Architecture **OQ-3** — the same account appearing twice in one entry is permitted, defensible, and **untested**, so the behaviour is unpinned. | **Open — the sole `[CHANGE]` in this spec.** | BUILD | **R16** discharged: exactly one new test in `tests/test_ledger.py`, zero `src/` change (G7), suite goes 43 → 44 (G1). |
| **X1** | ADR 0002's *Deciders* and *Rationale* sections cite `docs/questions/SEI-11.md`, which **does not exist** in this repo (`docs/questions/` contains only `SEI-8.md`). A dangling cross-reference in a **LOCKED, ACCEPTED** ADR. | **Open — out of scope for code.** | DOCUMENT | Raised as a documentation finding at DOCUMENT. **Do NOT edit `docs/decisions/0002-trial-balance-return-shape.md`** — ADRs are immutable records. The correct remedy is a note recorded at DOCUMENT (and, if a human wants the file restored, a separate ticket). This spec explicitly does **not** authorise creating `docs/questions/SEI-11.md`. |
| **OQ-2** *(carried, informational)* | No journal is retained (architecture D8), so the two legs of an entry cannot be re-associated after the fact. SEI-12 (reversal) will very likely need entry identity. | **Open by design.** | Future phase (SEI-12) | Out of scope here (§7). Recorded so SEI-12's design gate does not rediscover it. |
| **OQ-4** *(carried, informational)* | `to_dict()`'s status: carried from the prototype under ADR 0002's "lift largely as-is", documented in its own docstring as **not** one of ADR 0002's six required members, and covered by `test_to_dict_has_exact_shape`. | **Recorded, accepted.** | BUILD_AUDIT (challenge point only) | If BUILD_AUDIT reads ADR 0002's surface list as *exhaustive* rather than *minimal*, this is the item to raise. Absent that challenge, **no action** — removing it would delete a passing test for no requirement. |
| **RR-4** *(carried, informational)* | ADR 0002's "Not yet promoted into `CONTEXT.md`" note is now stale, the R12 fold-in having landed. | **Accepted.** | — | Deliberate: ADRs are locked records and are not rewritten. The fold-in is recorded in `CONTEXT.md`, which is the canonical glossary. |
| **P1** *(process, disclosed)* | The architecture generator disclosed that its prescribed Ruflo memory/trajectory protocol could not run (no MCP tools attached to that invocation). | **Disclosed, non-blocking.** | Orchestrator | Informational only; it does not affect any requirement's verifiability. |

---

## 7. Out of scope

Anything below that appears in a diff for this subphase is a **spec violation**, not an improvement.

1. **Any change to `src/`.** Every production requirement is `[VERIFY]`. R16 is test-only (G7 enforces this).
2. **Refactoring, reformatting, renaming, or re-commenting `Account`, `Money`, or their tests** — forbidden by AC4 / R4 and mechanically caught by G2.
3. **Renaming, reordering, reformatting, or "improving" any existing passing test.** They *are* the mechanical checks named in §4.
4. **Editing `.build-pipeline/artifacts/architecture-ledger-core.md`** — LOCKED and audit-passed. W1 is resolved by statement in §4.
5. **Editing either ADR** (`0001-*.md`, `0002-*.md`) — ACCEPTED, immutable records. This covers X1 and RR-4.
6. **Creating `docs/questions/SEI-11.md`** to satisfy X1's dangling link. Raise it at DOCUMENT; do not manufacture the referent.
7. **Reopening ADR 0001 or ADR 0002.** Option 4 of ADR 0002 is a *sequencing* permission, not a re-openable outcome; the public return type is the object.
8. **Reversal** — deferred to SEI-12 by ADR 0001's Follow-up. Nothing here may reach for a negative amount to express a correction.
9. **Persistence or a journal log** — `post()` returns the `JournalEntry`; `Ledger` stores no journal (D8). This also defers OQ-2 (entry identity).
10. **Multi-currency ledgers** — single-currency; a mismatched posting currency is a `ValueError` (D6).
11. **Hardening `_apply` / `accounts()` against a caller reaching through the underscore** — RR-1/RR-2 are accepted residual risks with a named compensating control (I7).
12. **Moving `AccountKind` to a shared module** (architecture OQ-1) — deliberately undecided; no current requirement.
13. **Removing `to_dict()`** (OQ-4) — it has a passing test; removal reduces coverage for no requirement.
14. **Broadening `__init__.py`'s `__all__`** beyond what ships, or re-exporting `InvalidAmount` / `InsufficientFunds` (callers reach them at `ledger.account`, as `tests/test_ledger.py` does).
15. **Merging `research/trial-balance-shape`**, or importing `book.py`, `tui.py`, the prototype's dict/row shapes, `ACCOUNT_KINDS`, or `report_sort_key` (G6).
16. **Adding tooling** — no linter, formatter, type-checker, coverage tool, CI config, or dependency. `CLAUDE.md` names exactly one validation command: `pytest -q`.
17. **Committing to `main`** — feature branches only; agents open PRs, humans merge (`CLAUDE.md` → Branch policy).

---

## 8. Definition of done

Subphase `a` is done when **all** of the following hold simultaneously. Each is checkable by a named command or a named test; none is a judgement call.

1. **R1–R15 verified with no edit.** Each carries a recorded evidence line (file:line for source-read verifications, test name for behavioural ones). No `[VERIFY]` requirement produced a diff.
2. **R16 discharged.** Exactly one new test function exists in `tests/test_ledger.py`, it references OQ-3 in its docstring, it asserts all five of R16's numbered facts, and no other test was touched.
3. **G7 clean.** R16's commit changes **no** file under `src/`.
4. **G1 green, verbatim.** `pytest -q` → exit `0`, `44 passed`, no failures/errors/skips. Raw output pasted into the completion report (W2).
5. **G2 empty, verbatim.** The AC4 frozen-file `git diff` produces no output on the final tree. Raw output (i.e. the empty result plus exit code) pasted into the completion report (W2).
6. **G3, G4, G5, G6, G8 pass** as specified in §5.
7. **AC1–AC4 each demonstrably satisfied** via the authoritative §4 table, with R8 credited to AC1 as well as AC3 (W1).
8. **Carried items are all accounted for:** W1 resolved by §4's statement; W2 discharged by attached verbatim gate output; N1 discharged by R16; X1 **still open and explicitly handed to DOCUMENT** with a "do not edit the ADR" instruction attached; OQ-2, OQ-4, RR-4, P1 recorded as informational.
9. **Nothing in §7 appears in the diff.**
10. **Branch policy honoured** — work lands on `red/sei-9-add-a-ledger-aggregate-enforcing-double-entry-across` and reaches `main` only through a PR a human merges.
