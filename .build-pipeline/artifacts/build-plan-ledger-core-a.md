# BUILD PLAN — SEI-9 / phase `ledger-core` / subphase `a`

**Source spec:** `.build-pipeline/artifacts/spec-ledger-core-a.md` (locked)
**Target:** `daaec1c`, base `5c28f22`
**Shape:** 13 of 15 requirements are `[VERIFY]` — expected outcome **no change**. Two are `[CHANGE]`: R12 (CONTEXT.md fold-in), R13 (dangling docstring path). One spec-audit MINOR folded in as documentation only.
**Baseline recorded before any edit:** `pytest -q` → **43 passed**; `git diff 5c28f22 -- <AC4 files>` → **empty**.

## 1. Ordered steps

### Step 0 — Record the baseline (no edits)
- **Do:** capture collected-test count and the AC4a diff *before* touching anything; R15/A15 requires the final count be no lower.
- **Discharges:** precondition for R15, R4.
- **Check:** `pytest -q` → `43 passed`; `git diff 5c28f22 -- src/ledger/account.py src/ledger/money.py tests/test_account.py tests/test_money.py` → empty.

### Step 1 — Read-only verification sweep (expected: zero edits)
- **Do:** confirm HEAD satisfies R1–R11 and R14 by reading `ledger.py`, `trial_balance.py`, `__init__.py`, `test_ledger.py`, `test_trial_balance.py`. Record pass/fail per requirement. **Do not refactor, rename, or reformat anything that already conforms.**
- **Anchors confirmed during planning** (re-confirm, do not re-derive): `AccountKind` declares asset→expense in report order and `trial_balance()` builds `kind_order` via `enumerate(AccountKind)` with an `a.name` tie-break — R6/A6a–A6c, no second hard-coded list; `post()` validates count → positivity → known account → currency → balance *before* the apply loop (R2/R10/I3); `ledger.py` imports only `InvalidAmount` from `.account` (R4/A4b); `trial_balance.py` imports only `.money` (R9/A9); `TrialBalanceRow` keeps `debit`/`credit` separate, sign only in `LedgerAccount._balance` and `TrialBalance.__getitem__` (R11/A11); `_fmt(90)` → `0.90`, and `str(TrialBalance(rows=()))` is safe because `width` maxes against `len("TOTAL")` (R7/A7).
- **Discharges:** R1–R11, R14.
- **Check:** `ls src/ledger/` shows no `book.py`/`tui.py`; `grep -rnE "^ACCOUNT_KINDS[[:space:]]*=|^[[:space:]]*def report_sort_key|^class Book\b" src/` → none; `trial_balance.py` imports only `dataclasses` + `.money`; test inventory covers A1/A2/A3 (A14).
- **If a gap is found:** remediate *minimally and in place* here, before Steps 2–4.

### Step 2 — R13: fix the dangling module-docstring reference
- **Do:** in `src/ledger/ledger.py`, replace the `.build-pipeline/subphase-p1s1.md` citation on line 3 with citations to **both** `docs/decisions/0001-non-positive-amounts.md` and `docs/decisions/0002-trial-balance-return-shape.md`. **Retain all four existing bullets verbatim** — only the dangling path is replaced. No code below the docstring changes.
- **Discharges:** R13 / A13.
- **Check:** `grep -rn --include='*.py' "\.build-pipeline" src/` → none; both cited paths exist; `grep -n "0002-trial-balance-return-shape" src/ledger/ledger.py` → hits in the docstring.

### Step 3 — MINOR: sanction `TrialBalance.to_dict()` as carried-over prototype surface
- **Do:** add a 1–2 line method docstring on `TrialBalance.to_dict()` stating it is the prototype's JSON-export shape lifted under ADR 0002's "lift `TrialBalance`/`TrialBalanceRow`" instruction, and is **not** part of ADR 0002's six required members. **Do not delete `to_dict()`** — `test_to_dict_has_exact_shape` exercises it and removal would drop the count below the R15 baseline.
- **Discharges:** spec-audit MINOR; keeps R5/R9 intact.
- **Check:** `pytest -q tests/test_trial_balance.py` passes; `git diff -- src/ledger/trial_balance.py` shows docstring lines only; no behaviour change.

### Step 4 — R12: fold ADR 0002's four domain terms into `CONTEXT.md`
- **Do:** add a `## Trial balance` heading **after** the existing `## Accounts` section, containing exactly four terms in CONTEXT.md's definition-list format (`**Term**` on its own line, `: definition` next): **Trial balance**, **Account kind / classification**, **Report order**, **Out of balance** — faithful to ADR 0002's *Domain terms*.
  - Preserve the load-bearing clauses in substance: Report order is *"never the order postings happened to arrive in"*; Out of balance reporting is *"never opt-in"*.
  - At least one term links `docs/decisions/0002-trial-balance-return-shape.md`, mirroring how **Amount** cites ADR 0001.
  - **Glossary discipline (I10):** definitions only. No code identifiers (`AccountKind`, `TrialBalance`, `.rows`, `enumerate`), no implementation detail.
  - **Do not** amend `docs/decisions/0002-*.md` — its "Not yet promoted" note goes stale by design (out-of-scope).
- **Discharges:** R12 / A12.
- **Check:** `## Trial balance` is the last heading, after `## Accounts`; the two clauses and the ADR link all present; manual read for I10.

### Step 5 — Final gate
Re-run the full suite and all mechanical checks cold (§3).

## 2. Sequencing + dependencies
- **Step 0 before everything** — R15's "count not lower" is meaningless without a baseline, and the AC4a diff must be proven clean *before* edits so a later non-empty diff is unambiguously ours.
- **Step 1 before Steps 2–4** — remediation must be minimal and in place; discovering a gap after doc edits muddies the diff and rollback.
- **Steps 2, 3, 4 are mutually independent** (three disjoint files, docs-only). Ordered so the two `src/` docstring touches land together and `CONTEXT.md` — the only I10-sensitive edit — is last.
- **Step 2 before the A13 grep**, and the grep must be scoped `--include='*.py'` or run after a `pytest`: a stale `__pycache__/ledger.cpython-*.pyc` still contains the old string and makes an unscoped grep report `Binary file ... matches`. `__pycache__/` is gitignored — a false positive, not a defect.
- **Step 5 after all edits** — nothing is complete until the suite is green from a clean process.

## 3. Verification gates

| Gate | Command | Pass condition |
|---|---|---|
| G1 — suite (R15/A15) | `pytest -q` | exit 0, `43 passed`, no `failed`/`error`/`skipped`, count >= baseline |
| G2 — AC4a frozen files (R4) | `git diff 5c28f22 -- src/ledger/account.py src/ledger/money.py tests/test_account.py tests/test_money.py` | **empty output** |
| G3 — A13 dangling path | `grep -rn --include='*.py' "\.build-pipeline" src/` | no matches |
| G4 — A13 paths resolve | `ls docs/decisions/0001-*.md docs/decisions/0002-*.md` | both exist, both cited in the docstring |
| G5 — A12 CONTEXT.md | grep headings + the two clauses + the ADR link | `## Trial balance` after `## Accounts`; four `**Term**`/`: definition` pairs; manual I10 read |
| G6 — A9 no prototype carry-over | `ls src/ledger/` + `grep -rnE "^ACCOUNT_KINDS[[:space:]]*=|^[[:space:]]*def report_sort_key|^class Book\b" src/` | no `book.py`/`tui.py`; no code-construct matches; `trial_balance.py` does not import `ledger` |
| G7a — blast radius | `git diff --stat` | exactly three files: CONTEXT.md, src/ledger/ledger.py, src/ledger/trial_balance.py |
| G7b — docstring-only | `git diff -- src/ledger/ledger.py src/ledger/trial_balance.py` | every changed line inside `src/` is within a docstring; no executable statement changed |

## 4. Coverage map

| Req | Type | Discharged by | Gate |
|---|---|---|---|
| R1 Named accounts / balanced postings | VERIFY | Step 1 | G1 (A1) |
| R2 Atomic rejection | VERIFY | Step 1 | G1 (A2, A10c) |
| R3 Trial balance sums to zero | VERIFY | Step 1 | G1 (A3) |
| R4 `Account`/`Money` untouched | VERIFY | Step 0 + 1 | **G2** (A4a), G1 (A4b) |
| R5 `TrialBalance` full surface | VERIFY | Step 1 (+3 leaves intact) | G1 (A5) |
| R6 Report order = classification | VERIFY | Step 1 | G1 (A6a, A6b), read (A6c) |
| R7 `__str__` unprompted alarm | VERIFY | Step 1 | G1 (A7) |
| R8 Kind owned by `Ledger` | VERIFY | Step 1 | G1 (A8a–A8c), G6 |
| R9 Lifted module stays pure | VERIFY | Step 1 | **G6** (A9) |
| R10 Positive amounts at boundary | VERIFY | Step 1 | G1 (A10a, A10b) |
| R11 No signed amount as direction | VERIFY | Step 1 | read (A11), G1 |
| **R12 CONTEXT.md fold-in** | **CHANGE** | **Step 4** | **G5** (A12) |
| **R13 Docstring reference** | **CHANGE** | **Step 2** | **G3 + G4** (A13) |
| R14 Required test coverage | VERIFY | Step 1 | inventory (A14) |
| R15 `pytest -q` green | VERIFY | Step 5 | **G1** (A15) |
| MINOR `to_dict()` sanctioned | doc | Step 3 | G1, G7a, G7b |

## 5. Rollback
Every step is docs-only and confined to one file, so rollback is per-file and lossless:
- Step 2 red → `git checkout -- src/ledger/ledger.py`
- Step 3 red → `git checkout -- src/ledger/trial_balance.py`
- Step 4 red → `git checkout -- CONTEXT.md`
- Frozen file touched (G2 non-empty) → `git checkout 5c28f22 -- src/ledger/account.py src/ledger/money.py tests/test_account.py tests/test_money.py`, then re-run G1 + G2.
- Total abort → `git checkout -- CONTEXT.md src/ledger/ledger.py src/ledger/trial_balance.py`. Do **not** `git checkout .` or `git clean` — the untracked `.build-pipeline/artifacts/`, `packets/`, `status/`, `_pump/` are live pipeline state.

## 6. Risks
1. **Touching `Account`/`Money` violates AC4/I9 (highest).** Step 1 is a *reading* pass; the temptation is to "tidy" `account.py` or move `InvalidAmount`. Forbidden. `ledger.py` must keep importing **only** `InvalidAmount` — importing `Account` reintroduces the `InsufficientFunds` guard that wrongly refuses a normal credit to equity/liability. G2 must run at the final gate, not just the baseline.
2. **`CONTEXT.md` stops being a glossary (I10).** Copy the four definitions' *meaning*, not the ADR's mechanism talk. Section belongs after `## Accounts` — inserting mid-file breaks the Money→Accounts reading order.
3. **Rewriting instead of verifying.** 13 requirements expect **no change**. A refactor that keeps the suite green still violates the out-of-scope list. G7 bounds the diff to three files.
4. **Deleting `to_dict()` to "clean up".** Would break `test_to_dict_has_exact_shape`, drop the count below 43, fail R15/A15. Resolution is documentation, not removal.
5. **Stale `__pycache__` false-positives G3.** Scope the grep or run after `pytest`. Do not delete `__pycache__` as a "fix" — it is gitignored build output.
6. **Amending ADR 0002.** Locked record; the fold-in is recorded in `CONTEXT.md` only. Out-of-scope.
7. **Losing a load-bearing clause in paraphrase.** "never the order postings happened to arrive in" and "never opt-in" are checked as literal strings by A12.
8. **Docstring narration matching the code-construct grep.** `src/ledger/trial_balance.py` lines 8–9 narratively mention dropped prototype concepts (ACCOUNT_KINDS, report_sort_key, class Book) in the module docstring. The code-construct-scoped grep filters these out, but a reader reviewing G6 should know **not** to edit the docstring to satisfy the gate — the docstring is intended to remain as a historical record.
