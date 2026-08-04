# BUILD PLAN — SEI-9 / phase `ledger-core` / subphase `a`

**Ticket:** SEI-9 — add a `Ledger` aggregate enforcing double-entry across accounts
**Phase:** `ledger-core` · **Subphase:** `a` (the only subphase)
**Target repo (work only here):** `C:\Users\red\dev\symphony-workspaces\SEI-9`
**Branch:** `red/sei-9-add-a-ledger-aggregate-enforcing-double-entry-across` · **Base:** `5c28f22` · **HEAD at plan time:** `657aacf`
**Source of "what":** `.build-pipeline/artifacts/spec-ledger-core-a.md` (LOCKED). This document is the "how" and adds no requirement of its own.
**Binding, non-re-openable inputs:** ADR 0001 (ACCEPTED), ADR 0002 (ACCEPTED, binding on SEI-9), `.build-pipeline/artifacts/architecture-ledger-core.md` (LOCKED), `CONTEXT.md`, `CLAUDE.md`.

---

## 0. What this build actually is

The implementation **already exists at HEAD `657aacf`** and `pytest -q` reports **43 passed**. This is therefore predominantly a **verification** plan.

- **15 of 16 spec requirements (R1–R15) are `[VERIFY]`.** For each, *making no edit is the correct outcome*. A rewrite, reformat, rename, or "improvement" of a `[VERIFY]`-conformant artifact is a spec violation (spec §7.3), not a courtesy.
- **Exactly one requirement is `[CHANGE]`: R16.** It adds **one** new characterisation test to `tests/test_ledger.py` and changes **zero** production source.
- **Expected test count: 43 before R16, 44 after.** Never fewer than 43.

Every command below was executed read-only against the worktree at `657aacf` while this plan was written, and every stated pass condition is the output actually observed. If a command's real output disagrees with the pass condition stated here, that disagreement is itself a finding — record it and follow §9 (Rollback), do not "fix" the command.

**One carve-out, and only one.** Several Phase-D checks are diff- or working-tree-based, so their output legitimately changes once the R16 change is committed at step **G20**. Running such a check on the wrong side of that commit yields a **false** disagreement. Before treating any Phase-D result as a finding, check **§7.0**, which states for every Phase-D/E pass condition whether it is valid pre-commit, post-commit, or both. A pre/post-commit mismatch is a **sequencing mistake** — recover per **§9.6** and do not escalate it under this paragraph.

---

## 1. Notation, environment, and hard constraints

### 1.1 Step IDs vs. spec gate IDs — read this before executing anything

Throughout this plan, **`G1`…`G21` are steps *of this plan***. The locked spec's §5 validation gates are always written with an explicit prefix — **spec-gate G1** … **spec-gate G8** — and never bare. §8 carries the full crosswalk. Do not assume step `Gn` equals spec-gate `Gn`; mostly it does not.

### 1.2 Shell

All commands are POSIX shell, run from the **repo root** `C:\Users\red\dev\symphony-workspaces\SEI-9` in **Windows Git Bash**. Every command in this plan was verified runnable there. Start each session with:

```bash
cd /c/Users/red/dev/symphony-workspaces/SEI-9
```

### 1.3 Python / pytest — the one thing that wastes a build cycle if you get it wrong

The `ledger` package is installed **only in the repo's `.venv`**. Run pytest as:

```bash
.venv/Scripts/python.exe -m pytest -q
```

**Do NOT run `pytest -q` or `python -m pytest -q` bare.** Verified failure mode of the bare form:

```
ERROR tests/test_account.py
ERROR tests/test_ledger.py
ERROR tests/test_money.py
ERROR tests/test_trial_balance.py
!!!!!!!!!!!!!!!!!!! Interrupted: 4 errors during collection !!!!!!!!!!!!!!!!!!!
4 errors in 0.09s
```
(Four `ERROR` lines, one per test module — **all four** modules fail to collect, which is why the summary says `4 errors`. Each error is `ModuleNotFoundError: No module named 'ledger'`; exit code `2`.)

`CLAUDE.md` names the validation command as `pytest -q`; `.venv/Scripts/python.exe -m pytest -q` is that same command correctly bound to this repo's interpreter. It is **not** a tooling addition (spec §7.16) — no dependency, config, or tool is being introduced.

### 1.4 Artifacts that must NOT be edited by any step of this build

| Artifact | Why | Enforced by |
|---|---|---|
| `docs/decisions/0001-non-positive-amounts.md` | ACCEPTED ADR, immutable record (spec §7.5) | Step G18 |
| `docs/decisions/0002-trial-balance-return-shape.md` | ACCEPTED ADR, immutable record (spec §7.5, carried item X1) | Step G18 |
| `.build-pipeline/artifacts/architecture-ledger-core.md` | LOCKED, audit-passed (spec §7.4, carried item W1) | Step G18 |
| `src/ledger/account.py`, `src/ledger/money.py` | Frozen by AC4 / R4 | Steps G2, G19 |
| `tests/test_account.py`, `tests/test_money.py` | Frozen by AC4 / R4 | Steps G2, G19 |
| `src/ledger/ledger.py`, `src/ledger/trial_balance.py`, `src/ledger/__init__.py` | R1–R11 are all `[VERIFY]`; spec §7.1 forbids **any** `src/` change | Steps G16, G17(a) (pre-commit), G18, G21 (post-commit) |
| `CONTEXT.md` | R12 already discharged at `657aacf`; verify-only | Step G18 |
| Every existing test function in `tests/test_ledger.py` | Spec §7.3 and R16's "other tests" constraint | Step G17 |
| `docs/questions/SEI-11.md` | Must **not** be created (spec §7.6) | Step G18 |

**No step in this plan writes, edits, or otherwise directs a builder toward editing any of the above.** The only file the builder edits is `tests/test_ledger.py`, at step G15.

Several steps *do* **read** these artifacts — that is the point of a verification plan, and reading is always permitted. Specifically: G10/G11/G13 grep across `src/ledger/` (including the AC4-frozen `account.py` and `money.py`); G14(e) executes the frozen `tests/test_account.py` and `tests/test_money.py`; G12 reads `CONTEXT.md`; and G2/G19 diff all four AC4-frozen files. None of these mutates anything.

---

## 2. Blast radius — the permitted touch surface

### 2.1 Permitted

| Path | Permitted operation | Step |
|---|---|---|
| `tests/test_ledger.py` | **Append** exactly one new test function at end of file | G15 |
| `.build-pipeline/**` | Pipeline bookkeeping written by the orchestrator/FSM (status, checkpoints, packets, this artifact) — **not** by the builder | — |

That is the whole list. `src/` gets **zero** bytes of change. No new file is created anywhere.

### 2.2 The command that proves nothing else changed

**Builder-scoped** (only `tests/test_ledger.py` may appear):

```bash
git status --porcelain -uall -- . ':(exclude).build-pipeline'
```
- **Before G15** (verified at `657aacf`): **no output**, exit `0`.
- **After G15, before the G20 commit:** exactly one line, exactly ` M tests/test_ledger.py`.
- **After the G20 commit:** **no output**, exit `0` — the change is now in history, not in the working tree. This is expected and is **not** a failure. (This is why G18 is a **pre-commit-only** check; see §7.0.)
- Any other line — any `src/` path, any `docs/` path, any `??` untracked path — is a **blast-radius breach**: stop, revert that path, and follow §9.

**Absolute** (nothing outside the permitted set may appear):

```bash
git status --porcelain -uall -- . ':(exclude).build-pipeline' ':(exclude)tests/test_ledger.py'
```
- **Pass at every point in this plan — before *and* after the G20 commit:** **no output**, exit `0`. Verified empty at `657aacf`.

`__pycache__/`, `*.py[cod]`, `.venv/`, `*.egg-info/` and `.pytest_cache/` are in `.gitignore`, so running pytest cannot pollute either command's output. (Verified: `git status --porcelain -- src/ tests/` is empty after a full pytest run.)

---

## 3. Sequencing and dependencies

Five phases, strictly ordered. Within a phase, steps are independent unless a dependency is named.

```
PHASE A  preflight / baseline (no edits)
  G1 --+  baseline suite = 43 passed
  G2 --+- AC4 frozen-file diff empty
  G3 --+  worktree clean under src/ and tests/
        |   ALL THREE MUST PASS before Phase B.
        v
PHASE B  static + behavioural [VERIFY] (no edits) -- G4..G14 are mutually independent
  G4  R1,R8  public surface          G10 R11 no parallel signed direction
  G5  R2,R10 validate-before-mutate  G11 prototype scaffolding absent
  G6  R9     module purity           G12 R12 CONTEXT.md fold-in
  G7  R6     report order            G13 R13 docstring paths resolve
  G8  R7     unprompted alarm        G14 R3,R14 behavioural tests green
  G9  R5     TrialBalance surface
        |   ALL OF G4..G14 MUST PASS (or be escalated per §9) before Phase C.
        v
PHASE C  the single [CHANGE]
  G15 R16 -- append one test to tests/test_ledger.py
        |
        v
PHASE D  post-change verification -- ALL PRE-COMMIT (no further edits)
  G16 full suite = 44 passed                                        (depends on G15)
  G17 R16 shape: +1 test def, 0 src/, 0 existing-test lines removed (depends on G15)
      -- sub-checks (a)pre,(b),(c),(d),(e),(f); ALL run BEFORE the commit
  G18 blast radius clean                                            (depends on G15)
  G19 AC4 frozen-file diff re-run on the FINAL tree                 (depends on G15)
        |   ALL OF G16..G19 MUST PASS *BEFORE* THE COMMIT.
        v
PHASE E  commit, then the one post-commit check
  G20 commit the R16 change                     (depends on G16,G17,G18,G19 all passing)
        |
        v
  G21 G17(a) COMMITTED form: git diff --stat HEAD~1 HEAD -- src/   (depends on G20)
```

> **THE COMMIT BOUNDARY — read this before running anything in Phase D.**
> The commit happens at **G20**, and at **no other point**. Everything in Phase D (G16, G17 including its `(a)` working-tree form, G18, G19) is run **while the R16 change is still an uncommitted working-tree modification**. Only **G21** runs after the commit.
> Running a Phase-D check after committing produces **false failures** — for example `git diff HEAD -- tests/test_ledger.py | grep -c '^+def test_'` prints `1` before the commit but `0` with exit `1` after it, and G18's builder-scoped `git status` goes from one line to empty. Neither is a defect; both are the arithmetic of the commit. Do **not** route such an outcome into §9. §7.0 states the applicability of every Phase-D pass condition explicitly so nothing has to be inferred.

**Why Phase A precedes Phase B.** G1 establishes the 43-baseline that G16's `44 passed` is measured against; without it, a post-change count of 44 proves nothing. G3 establishes that any working-tree modification observed in Phase D was introduced by G15 and not pre-existing.

**Why all of Phase B precedes G15.** Every Phase-B step is read-only. If one fails, the failure is a defect *in the code as it stands at HEAD*, and it must be escalated and remediated (§9) **before** a new test is layered on top — otherwise the R16 diff and the remediation diff are entangled and G17 can no longer prove R16 was test-only.

**Why G16–G19 all follow G15.** They measure the tree *after* the only edit. G19 deliberately re-runs the AC4 check that G2 already ran, because spec §5 requires spec-gate G2 to be executed on the **final** tree with its raw result attached (carried item W2).

**Why G20 (the commit) follows all of G16–G19.** Every §9.4/§9.5 remedy is a working-tree revert (`git checkout -- <path>`), which only works while the change is uncommitted. Committing first would put the one file this build touches beyond the reach of the plan's own rollback, and would simultaneously invalidate the working-tree checks (G17(b)–(f), G18) that prove R16's shape. Commit last, once every shape and blast-radius claim has already been observed and captured.

---

## 4. Phase A — preflight and baseline

### G1 — Baseline suite (43 passed)

**Discharges:** R15 (baseline half), W2 (evidence part 1). **Spec-gate:** G1 (first execution).

```bash
.venv/Scripts/python.exe -m pytest -q
```

**Pass condition:** exit code `0`; final line is `43 passed in <t>s`. Zero `failed`, zero `error`, zero `skipped`, zero `xfailed`, and **no `warnings summary` block**.
**Observed at `657aacf`:**
```
...........................................                              [100%]
43 passed in 0.03s
```
**Capture VERBATIM** (stdout + exit code) into the BUILD completion report — a paraphrase such as "tests pass" does not discharge W2.

Per-file composition, for diagnosing any deviation (verified via `--collect-only`): `tests/test_account.py` 18, `tests/test_money.py` 4, `tests/test_ledger.py` 16 (15 `def test_` + 1 extra from the 2-way `parametrize`), `tests/test_trial_balance.py` 5. Total 43.

**On failure:** do not proceed. HEAD is not in the state the spec was written against; this is an escalation per §9.3, not something to patch around.

### G2 — AC4 frozen-file diff (first execution)

**Discharges:** R4, AC4, I9. **Spec-gate:** G2 (first execution).

```bash
git diff 5c28f22 -- src/ledger/account.py src/ledger/money.py tests/test_account.py tests/test_money.py
```

**Pass condition:** **empty output**, exit code `0`. Verified empty at `657aacf`.
**Capture VERBATIM** (the empty result *and* the exit code).

### G3 — Working tree clean under `src/` and `tests/`

**Discharges:** preflight for the blast-radius argument in G17/G18.

```bash
git status --porcelain -- src/ tests/
```

**Pass condition:** **no output**, exit code `0`. Verified empty at `657aacf`.
**On failure:** an uncommitted change already exists under `src/` or `tests/`. Stop and escalate (§9.3); do not begin G15 on a dirty tree, because G17's "exactly one added test def" check would then be measuring two changes at once.

---

## 5. Phase B — the `[VERIFY]` steps (read-only; making no edit is the correct outcome)

> **Standing rule for all of Phase B:** these steps *confirm and record*. None of them authorises an edit. If a step passes, write the evidence line into the completion report and move on. If a step fails, go to §9.

### G4 — R1, R8: public aggregate surface

**Discharges:** R1, R8 (surface half); AC1; architecture IF-1, F1.

```bash
grep -n "def open_account\|def accounts\|def post\|def trial_balance\|def __init__" src/ledger/ledger.py
```

**Pass condition:** exactly these six lines, in this order (verified verbatim at `657aacf`):
```
96:    def __init__(self, name: str, kind: AccountKind, currency: str) -> None:
134:    def __init__(self, currency: str = "USD") -> None:
138:    def open_account(self, name: str, kind: AccountKind) -> LedgerAccount:
159:    def accounts(self) -> list[LedgerAccount]:
162:    def post(self, memo: str, postings: Sequence[Posting]) -> JournalEntry:
217:    def trial_balance(self) -> TrialBalance:
```
This shows `Ledger(currency: str = "USD")`, `open_account(name, kind) -> LedgerAccount` with `kind` **required and positional** (R8), `accounts() -> list[LedgerAccount]`, `post(memo, postings) -> JournalEntry`, and `trial_balance() -> TrialBalance` — the whole of IF-1.

**Behavioural half of R8** is covered by G14's runs (`test_open_account_rejects_kind_that_is_not_an_accountkind` → `TypeError` at the call site; `test_open_account_rejects_empty_name`; `test_duplicate_account_rejected_without_mutating_state`) and by I11's read-only-`kind` assertion inside `test_ledger_account_public_surface_cannot_break_invariants`.

### G5 — R2, R10: validate-before-mutate, five passes, apply loop last

**Discharges:** R2, R10; AC2; I1, I3; architecture D4, NFR-1.

```bash
grep -n "postings = tuple(postings)\|raise UnbalancedEntry\|raise InvalidAmount\|raise UnknownAccount\|currency mismatch\|_apply(posting.direction" src/ledger/ledger.py
```

**Pass condition:** exactly these seven lines, in this order (verified verbatim at `657aacf`):
```
178:        postings = tuple(postings)
181:            raise UnbalancedEntry("a journal entry needs at least two postings")
185:                raise InvalidAmount(
192:                raise UnknownAccount(posting.account)
197:                    f"currency mismatch: posting to {posting.account!r} is "
208:            raise UnbalancedEntry(
213:            self._accounts[posting.account]._apply(posting.direction, posting.amount)
```
The load-bearing fact is **line 213 > line 208**: the single `_apply` call site is strictly after all five validation passes (a: 180–181, b: 183–188, c: 190–192, d: 194–199, e: 201–210). Line 178 is the `Sequence`→`tuple` materialisation that stops a generator from being exhausted by the validators (architecture F2 step 2).

Additionally confirm by reading `src/ledger/ledger.py:183–188` that pass (b) is a `for posting in postings:` loop over **every** posting, not `postings[0]` — this is R10's mutant-killer clause. The behavioural proof is `test_non_positive_amount_rejected_when_not_first_posting`, run in G14(b).

### G6 — R9 / I8: `trial_balance.py` stays pure and liftable

**Discharges:** R9, I8; architecture D5, IF-3. **Spec-gate:** G4.

```bash
grep -n "^from\|^import" src/ledger/trial_balance.py
```
**Pass condition:** exactly these three lines and no others (verified verbatim):
```
16:from __future__ import annotations
18:from dataclasses import dataclass
20:from .money import Money
```

Confirm the count and the absence of forbidden names with:
```bash
grep -c "^from\|^import" src/ledger/trial_balance.py
grep -n "^from\|^import" src/ledger/trial_balance.py | grep -n "ledger\|AccountKind"
```
**Pass condition:** the first command prints `3` (exit `0`); the second prints **nothing** and exits `1` (grep's no-match exit). Both verified at `657aacf`.

### G7 — R6 / I6: report order is classification order, derived programmatically

**Discharges:** R6, I6; ADR 0002 finding 1; architecture D3, NFR-6.

```bash
grep -n "enumerate(AccountKind)\|kind_order\[a.kind\], a.name" src/ledger/ledger.py
```
**Pass condition:** exactly these two lines (verified verbatim):
```
219:        kind_order = {kind: index for index, kind in enumerate(AccountKind)}
221:            self._accounts.values(), key=lambda a: (kind_order[a.kind], a.name)
```
This proves (i) order is derived from `AccountKind`'s declaration order via `enumerate`, so **no second ordering list exists to drift**, and (ii) the sort key is the **total** pair `(kind_order, name)`, so ties within a kind resolve alphabetically rather than falling back to insertion (= posting) order.

Behavioural proof: `test_report_order_is_classification_not_posting_order` and `test_report_order_ties_broken_alphabetically_within_kind`, run in G14(d).

### G8 — R7 / I7: `__str__` announces out-of-balance unprompted

**Discharges:** R7, I7; ADR 0002 finding 3; architecture F4.

```bash
grep -n "def __str__\|is_balanced\|OUT OF BALANCE" src/ledger/trial_balance.py
```
**Pass condition:** exactly these five lines (verified verbatim):
```
49:    def is_balanced(self) -> bool:
64:            "balanced": self.is_balanced,
78:    def __str__(self) -> str:
91:        if not self.is_balanced:
93:            lines.append(f"OUT OF BALANCE by {_fmt(delta).strip()} {self.currency}")
```
The load-bearing facts: `def __str__(self) -> str:` takes **no argument** beyond `self` — there is no flag to enable the alarm; and the alarm at line 93 is guarded only by `if not self.is_balanced:` at line 91 — no caller-side check participates. Also confirm by reading line 79 that the column width is `max([...] + [len("TOTAL")])`, which is why `str(TrialBalance(rows=()))` renders instead of raising on `max(())`.

Behavioural proof: `test_str_announces_out_of_balance_unprompted` and `test_str_renders_with_no_rows`, run in G14(d).

### G9 — R5: `TrialBalance` exposes all six ADR-0002 members, totals derived

**Discharges:** R5; AC3; ADR 0002 required surface; architecture IF-7.

```bash
grep -n "^    rows:\|def total_debits\|def total_credits\|def is_balanced\|def __getitem__\|def __str__\|@property" src/ledger/trial_balance.py
```
**Pass condition:** exactly these nine lines (verified verbatim):
```
37:    rows: tuple[TrialBalanceRow, ...]
40:    @property
41:    def total_debits(self) -> Money:
44:    @property
45:    def total_credits(self) -> Money:
48:    @property
49:    def is_balanced(self) -> bool:
52:    def __getitem__(self, account: str) -> Money:
78:    def __str__(self) -> str:
```
All six ADR-required members are present; `rows` is typed as a `tuple`; and `total_debits`, `total_credits`, `is_balanced` are each preceded by `@property` — i.e. **derived, not stored**, so they cannot drift from `rows`. Also confirm by reading `src/ledger/trial_balance.py:52–56` that `__getitem__` raises `KeyError(account)` when absent, and `:27–32` that `TrialBalanceRow` keeps `debit` and `credit` as **separate fields**.

`to_dict()` (line 58) is present and is **correct to leave alone** — carried item OQ-4, spec §7.13. Do not remove it.

### G10 — R11 / I2: no signed amount as a second expression of direction

**Discharges:** R11, I2; ADR 0001's "do not reintroduce signed amounts".

```bash
grep -rn --include='*.py' "Money(-" src/ledger/
```
**Pass condition:** exactly one line (verified verbatim):
```
src/ledger/ledger.py:126:        signed = amount if direction is Direction.DEBIT else Money(-amount.cents, amount.currency)
```
Sign is introduced in exactly one place — inside `LedgerAccount._apply`, as an internal delta converted **from** `Direction`. No public callable accepts a signed amount to mean a direction. The only other signed value in the phase is `TrialBalance.__getitem__`'s convenience return (`row.debit.cents - row.credit.cents`, line 55), which ADR 0001 explicitly permits as a *reporting* concern.

### G11 — Prototype scaffolding was not carried over as code

**Discharges:** R9's "not carried over" clause; spec §7.15. **Spec-gate:** G6.

```bash
grep -rn "^ACCOUNT_KINDS\|def report_sort_key\|class Book" src/ledger/*.py
```
**Pass condition:** **no output**, exit `1`. Verified at `657aacf`.
The patterns are deliberately **anchored**: `ACCOUNT_KINDS`, `report_sort_key` and `Book` *do* appear as prose in `src/ledger/trial_balance.py`'s module docstring explaining what was dropped. That is expected and permitted; a bare substring grep would false-positive on it.

### G12 — R12: ADR 0002's four terms are folded into `CONTEXT.md`

**Discharges:** R12, I10; architecture C9. **Spec-gate:** G5.

```bash
git diff 5c28f22 HEAD -- CONTEXT.md
```
**Pass condition:** a diff adding a `## Trial balance` section **after** `## Accounts`, containing all four terms in the file's `**Term**` / `: definition` format. Verified at `657aacf`: one hunk `@@ -50,3 +50,22 @@`, **19 added lines, 0 removed**, introducing `## Trial balance` and the terms **Trial balance**, **Account kind / classification**, **Report order**, **Out of balance**. (`22 − 3 = 19`, consistent with the hunk header.)

Confirm the added-line count mechanically:
```bash
git diff --numstat 5c28f22 HEAD -- CONTEXT.md
```
**Pass condition:** exactly `19	0	CONTEXT.md` (added, removed, path). Verified at `657aacf`.

> **Counting rule used throughout this plan.** A bare `git diff … | grep -c '^+'` over-counts by one, because the unified-diff **file header** `+++ b/CONTEXT.md` also starts with `+` (here it returns `20`, not `19`). Wherever this plan states an added-line count, the count is `git diff --numstat`, or a `grep` whose pattern is anchored so it cannot match the `+++`/`---` headers, or an explicit `| grep -v '^+++'` filter. The equivalent grep form, for cross-checking, is:
> ```bash
> git diff 5c28f22 HEAD -- CONTEXT.md | grep '^+' | grep -vc '^+++'
> ```
> which returns `19`, agreeing with `--numstat`. Verified at `657aacf`.

Confirm the two load-bearing clauses and the ADR link survived the fold, mechanically:
```bash
git diff 5c28f22 HEAD -- CONTEXT.md | grep -n "never the order postings happened to arrive in\|never opt-in\|0002-trial-balance-return-shape.md\|## Trial balance"
```
**Pass condition:** exactly these four lines (verified verbatim):
```
10:+## Trial balance
15:+[ADR 0002](docs/decisions/0002-trial-balance-return-shape.md).
23:+It is never the order postings happened to arrive in.
27:+balance's reason to exist, so reporting it is never opt-in.
```
Also confirm by reading `CONTEXT.md:54–72` that the added block is a **glossary** — meanings only, no code identifiers, no mechanisms (I10). (Citation carried verbatim from the LOCKED spec, which this plan has no authority to change; note that `CONTEXT.md` ends at line **71**, so the block in fact spans **54–71** and there is no line 72 to read. Read `54–71`.) **Make no edit**: R12 is already discharged at `657aacf`.

### G13 — R13: every path cited in a module docstring resolves

**Discharges:** R13; architecture C9. **Spec-gate:** G3.

```bash
grep -rn --include='*.py' "\.build-pipeline" src/
```
**Pass condition:** **no output**, exit `1`. Verified at `657aacf`. (`--include='*.py'` keeps compiled `__pycache__/*.pyc` out of the result; the spec's bare form also returns no matches here.)

Then prove every cited ADR path actually resolves:
```bash
for p in $(grep -rhIo --include='*.py' "docs/decisions/[0-9a-z-]*\.md" src/ | sort -u); do
  if [ -f "$p" ]; then echo "OK $p"; else echo "MISSING $p"; fi
done
```
**Pass condition:** exactly two lines, no `MISSING` (verified verbatim):
```
OK docs/decisions/0001-non-positive-amounts.md
OK docs/decisions/0002-trial-balance-return-shape.md
```
These are the only `.md` citations anywhere under `src/*.py` (verified locations: `src/ledger/account.py:17`, `src/ledger/ledger.py:4,5,9`, `src/ledger/trial_balance.py:4`).

### G14 — R3, R14, and the behavioural half of R1/R2/R5/R6/R7/R8/R10/R11

**Discharges:** R3, R14; AC1–AC3; I1–I7, I11; architecture C8.

Run the four selections below. All are read-only.

**(a) The three ticket-mandated tests exist and pass** (R14 (i),(ii),(iii)):
```bash
.venv/Scripts/python.exe -m pytest -q -k "test_post_balanced_entry_moves_both_balances or test_unbalanced_entry_leaves_no_partial_state or test_trial_balance_sums_to_zero"
```
**Pass condition:** exit `0`, final line `3 passed, 40 deselected in <t>s`. Verified at `657aacf`.
R14 (ii) is only satisfied because `test_unbalanced_entry_leaves_no_partial_state`'s rejected entry has `Posting("Cash", Direction.DEBIT, Money(1_000))` as its **first** posting — individually valid, so the test kills a mutant that applies postings one at a time. Confirm this by reading `tests/test_ledger.py:75–82`.

**(b) The whole new surface, both new test modules:**
```bash
.venv/Scripts/python.exe -m pytest -q tests/test_ledger.py tests/test_trial_balance.py
```
**Pass condition:** exit `0`, final line `21 passed in <t>s`. Verified at `657aacf`.

**(c) The two structural tests** (I4, I9, I11, NFR-3, NFR-4):
```bash
.venv/Scripts/python.exe -m pytest -q -k "test_ledger_does_not_touch_account or test_ledger_account_public_surface_cannot_break_invariants"
```
**Pass condition:** exit `0`, final line `2 passed, 41 deselected in <t>s`. Verified at `657aacf`.
`test_ledger_does_not_touch_account` is the AST walk asserting the import set from `.account` equals exactly `{"InvalidAmount"}` (R4's structural clause, IF-4).

**(d) Order, alarm, and report-surface tests** (R5, R6, R7):
```bash
.venv/Scripts/python.exe -m pytest -q -k "report_order or str_announces or str_renders_with_no_rows or required_surface or rows_is_a_tuple or to_dict_has_exact_shape"
```
**Pass condition:** exit `0`, final line `7 passed, 36 deselected in <t>s`. Verified at `657aacf`.

**(e) Frozen suites still green** (AC4's third mechanical check):
```bash
.venv/Scripts/python.exe -m pytest -q tests/test_account.py tests/test_money.py
```
**Pass condition:** exit `0`, final line `22 passed in <t>s`. Verified at `657aacf`.

> **Note on `deselected` counts:** they are `43 − selected` and are correct **only while run in Phase B**. After G15 the totals rise by one (e.g. (a) becomes `3 passed, 41 deselected`). If you re-run any of (a)/(c)/(d) in Phase D, expect the `deselected` number to be one higher; the `passed` number must be unchanged.

**Test-name inventory** for the completion report (R14's "named tests exist" clause):
```bash
grep -n "^def test_" tests/test_ledger.py
```
**Pass condition (Phase B):** 15 lines. After G15: 16 lines.

---

## 6. Phase C — the single `[CHANGE]`

### G15 — R16: characterise the same-account-twice-in-one-entry behaviour

**Discharges:** R16; carried item N1; architecture OQ-3.
**File touched — the only file this build edits:** `tests/test_ledger.py`
**Production source touched:** **none.** `src/` must be byte-identical before and after this step.

#### What to write

**Append** the following test function to the **end** of `tests/test_ledger.py` (after the existing final test, `test_ledger_account_public_surface_cannot_break_invariants`, which ends at line 380). Separate it from the preceding function by exactly two blank lines, matching the file's existing style. Do **not** insert it mid-file, do **not** reorder anything, and do **not** touch the import block.

**No import change is required or permitted.** Every name the test uses — `AccountKind`, `Direction`, `Ledger`, `JournalEntry`, `Money`, `Posting` — is already imported at `tests/test_ledger.py:7–17`, and the `_account` helper already exists at line 21. Adding or reordering an import would modify an existing line and fail G17(c).

```python
def test_same_account_twice_in_one_entry_applies_both_postings():
    """OQ-3: the same account may appear in more than one posting of a single
    entry; each posting is applied in sequence and the entry still balances.
    This is a characterisation test -- it pins the current, deliberate
    behaviour (a compound entry splitting one side across several lines is
    ordinary bookkeeping), it does not assert a new requirement."""
    book = Ledger()
    book.open_account("Cash", AccountKind.ASSET)
    book.open_account("Owner's Equity", AccountKind.EQUITY)

    entry = book.post(
        "compound investment",
        [
            Posting("Cash", Direction.DEBIT, Money(3_000)),
            Posting("Cash", Direction.DEBIT, Money(2_000)),
            Posting("Owner's Equity", Direction.CREDIT, Money(5_000)),
        ],
    )

    assert isinstance(entry, JournalEntry)
    assert len(entry.postings) == 3

    cash = _account(book, "Cash")
    equity = _account(book, "Owner's Equity")

    assert cash.balance == Money(5_000)
    assert cash.history() == [
        (Direction.DEBIT, Money(3_000)),
        (Direction.DEBIT, Money(2_000)),
    ]
    assert equity.balance == Money(-5_000)

    rows = book.trial_balance().rows
    assert len(rows) == 2
    assert sum(row.debit.cents - row.credit.cents for row in rows) == 0
```

#### Why each assertion is there — exact mapping to R16's five numbered facts

| R16 fact | Assertion(s) | What its removal would let a refactor silently break |
|---|---|---|
| 1. call succeeds; `JournalEntry` with 3 postings | `isinstance(entry, JournalEntry)`; `len(entry.postings) == 3` | postings collapsed or de-duplicated by account name |
| 2. `Cash.balance == Money(5_000)` | `cash.balance == Money(5_000)` | only one of the two `Cash` legs applied |
| 3. two history rows, in posting order | `cash.history() == [(DEBIT, Money(3_000)), (DEBIT, Money(2_000))]` | history collapsed to per-account-per-entry instead of per-posting, or reordered |
| 4. `Owner's Equity.balance == Money(-5_000)` | `equity.balance == Money(-5_000)` | the credit leg mis-signed or mis-applied |
| 5. 2 rows, signed sum 0 | `len(rows) == 2`; `sum(row.debit.cents - row.credit.cents for row in rows) == 0` | trial balance emitting one row *per posting* instead of per account, or the entry ceasing to balance |

**Pre-verified.** All five facts were executed against the implementation at `657aacf` before this plan was written and hold exactly as written above (`len postings: 3`; `cash.balance == Money(5000): True`; history matches; `equity.balance == Money(-5000): True`; `len(rows): 2`; signed sum `0`; rows `['Cash', "Owner's Equity"]`). This test is expected to pass on first run with **zero** production change. **If it does not pass, the correct response is §9.2 — investigate and record; it is NOT to modify `src/`.**

#### Binding constraints on this step (spec R16)

1. **Location:** `tests/test_ledger.py`. **No new file.**
2. **Count:** exactly **one** new test function. Not a `parametrize` family, not two functions.
3. **Production source:** **zero** change. `src/` byte-identical before and after.
4. **Other tests:** no existing test renamed, reordered, reworded, or otherwise modified.
5. **Docstring:** names **OQ-3** and states explicitly that it pins **current, deliberate** behaviour rather than asserting a new requirement. (The docstring above does both.)

---

## 7. Phase D — post-change verification (ALL PRE-COMMIT)

### 7.0 Commit-boundary applicability of every Phase-D / Phase-E pass condition

**Every step in this §7 runs while the R16 change is still uncommitted.** The commit is step **G20** (§7A), and it is the *last* thing that happens before G21. Nothing below is to be re-run after the commit unless this table says so.

| Step / sub-check | Command | When it is valid | Post-commit behaviour (NOT a failure) |
|---|---|---|---|
| **G16** full suite | `.venv/Scripts/python.exe -m pytest -q` | **PRE-commit** (and harmlessly re-runnable post-commit) | unchanged — `44 passed` either side of the commit; this is the one check that is commit-agnostic |
| **G17(a)** working-tree form | `git diff --stat HEAD -- src/` | **PRE-commit only** | still empty here, but it stops proving anything about the commit; the committed form is **G21** |
| **G17(b)** one test def added | `git diff HEAD -- tests/test_ledger.py \| grep -c '^+def test_'` | **PRE-commit only** | prints `0`, exit `1` — the diff is empty because the change moved into history |
| **G17(c)** nothing removed/modified | `git diff HEAD -- tests/test_ledger.py \| grep '^-' \| grep -v '^---'` | **PRE-commit only** | still empty, but vacuously — the diff itself is empty |
| **G17(d)** no new file under `tests/` | `git status --porcelain -uall -- tests/` | **PRE-commit only** | empty, not ` M tests/test_ledger.py` |
| **G17(e)** docstring names OQ-3 | `grep -n "OQ-3" tests/test_ledger.py` | **PRE- or POST-commit** — reads the file, not the diff | unchanged |
| **G17(f)** inventory = 16 | `grep -n "^def test_" tests/test_ledger.py` | **PRE- or POST-commit** — reads the file, not the diff | unchanged |
| **G18** blast radius, builder-scoped | `git status --porcelain -uall -- . ':(exclude).build-pipeline'` | **PRE-commit only** | empty, not ` M tests/test_ledger.py` |
| **G18** blast radius, absolute | `… ':(exclude)tests/test_ledger.py'` | **PRE- or POST-commit** | unchanged — empty either side |
| **G19** AC4 frozen-file diff | `git diff 5c28f22 -- <4 frozen files>` | **PRE- or POST-commit** — compares against a fixed base, not `HEAD` | unchanged — empty either side |
| **G20** the commit | `git commit …` | the boundary itself | — |
| **G21** G17(a) committed form | `git diff --stat HEAD~1 HEAD -- src/` | **POST-commit only** | pre-commit it compares the two *previous* commits and is meaningless |

**Rule for the builder:** if a check in the "PRE-commit only" rows produces its post-commit shape, you committed too early. That is a **sequencing mistake, not a code defect** — it does **not** trigger §0's "record it and follow §9". Recover per §9.6.

### G16 — Full suite: 44 passed

**Discharges:** R15 (final), R16 (effect), W2 (evidence part 1, final). **Spec-gate:** G1 (final execution). **Depends on:** G15. **Commit boundary:** run **PRE-commit**.

```bash
.venv/Scripts/python.exe -m pytest -q
```
**Pass condition:** exit code `0`; final line reads `44 passed in <t>s`. Zero `failed`, zero `error`, zero `skipped`, zero `xfailed`, and **no `warnings summary` block introduced by this subphase**. **Never fewer than 43 passed.**
`44 = 43 (G1 baseline) + 1 (G15)`. A count of `43` means the new test was not collected; a count of `45` or more means more than one test was added, which breaches R16 constraint 2.
**Capture VERBATIM** (stdout + exit code) into the BUILD completion report.

### G17 — R16 is test-only, exactly one test, nothing existing modified

**Discharges:** R16 constraints 1–4 (working-tree evidence); spec §7.1. **Spec-gate:** G7 (working-tree form; the committed form is **G21**). **Depends on:** G15. **Commit boundary:** **every sub-check below runs PRE-commit.** Do not commit until (a)–(f), G18 and G19 have all passed and been captured.

**(a) No `src/` change — PRE-COMMIT form:**
```bash
git diff --stat HEAD -- src/
```
**Pass condition:** **no output**, exit `0`. Verified empty at `657aacf`. Any `src/` line here is a spec violation — revert it (§9.4).

> The **committed** form of this check (`git diff --stat HEAD~1 HEAD -- src/`) is **not** run here — it is only meaningful once the commit exists, so it lives in **§7A, step G21**, after G20. Running it now would compare `daaec1c..657aacf` and report a `src/` delta that has nothing to do with R16.

**(b) Exactly one test function added — PRE-COMMIT ONLY:**
```bash
git diff HEAD -- tests/test_ledger.py | grep -c '^+def test_'
```
**Pass condition:** prints exactly `1`, exit `0`. (Command form verified against the real historical diff `5c28f22..657aacf`, where it correctly printed `15`.) A `2` or more breaches R16 constraint 2; a `0` with exit `1` means nothing was added **— or that you have already committed**, in which case see §7.0 and §9.6, *not* §9.2.
The pattern `^+def test_` is anchored past the `+`, so it cannot match the unified-diff file header `+++ b/tests/test_ledger.py`; no `grep -v '^+++'` filter is needed and the printed number is the true added-definition count. (Cross-checked: `… | grep '^+def test_' | grep -vc '^+++'` returns the same `15` on `5c28f22..657aacf`.)

**(c) No existing line removed or modified — PRE-COMMIT ONLY:**
```bash
git diff HEAD -- tests/test_ledger.py | grep '^-' | grep -v '^---'
```
**Pass condition:** **no output**, exit `1`. A modified line appears in a unified diff as a `-`/`+` pair, so this single check catches renames, rewordings, reorderings, and deletions of any existing test — R16 constraint 4. The `grep -v '^---'` filter is what keeps the `--- a/tests/test_ledger.py` file header out of the result. (Command form verified against `5c28f22..657aacf`, where it correctly produced no output.) Post-commit this passes **vacuously** (the diff is empty), which is why it must be run before G20.

**(d) No new file under `tests/` — PRE-COMMIT ONLY:**
```bash
git status --porcelain -uall -- tests/
```
**Pass condition:** exactly one line, exactly ` M tests/test_ledger.py`. Any `??` line breaches R16 constraint 1. Post-commit this is empty; that is the commit, not a missing edit.

**(e) The docstring names OQ-3 — valid PRE- or POST-commit:**
```bash
grep -n "OQ-3" tests/test_ledger.py
```
**Pass condition:** at least one match, inside the new test's docstring, exit `0`. (Verified to produce no match at `657aacf`, i.e. it is genuinely new.) This reads the file rather than a diff, so the commit does not affect it.

**(f) Inventory — valid PRE- or POST-commit:**
```bash
grep -n "^def test_" tests/test_ledger.py
```
**Pass condition:** 16 lines (15 pre-existing + 1 new), the new one last. Verified at `657aacf`: `grep -c "^def test_" tests/test_ledger.py` returns `15` before G15. This reads the file rather than a diff, so the commit does not affect it.

### G18 — Blast-radius proof

**Discharges:** the §2 permitted-touch-surface contract; spec §7.2, §7.4, §7.5, §7.6, §7.16. **Spec-gate:** G8. **Depends on:** G15. **Commit boundary:** run **PRE-commit** (the builder-scoped form is pre-commit-only; the absolute form is valid either side).

**Builder-scoped — PRE-COMMIT ONLY:**
```bash
git status --porcelain -uall -- . ':(exclude).build-pipeline'
```
**Pass condition:** exactly one line, exactly ` M tests/test_ledger.py`. Post-commit this is empty — expected, not a failure (§7.0).

**Absolute — valid PRE- or POST-commit:**
```bash
git status --porcelain -uall -- . ':(exclude).build-pipeline' ':(exclude)tests/test_ledger.py'
```
**Pass condition:** **no output**, exit `0`. Verified empty at `657aacf`. This must hold at **every** point in the build, before and after G20.

Together these prove that `src/ledger/*.py`, `tests/test_account.py`, `tests/test_money.py`, `tests/test_trial_balance.py`, `CONTEXT.md`, `CLAUDE.md`, `README.md`, `pyproject.toml`, `docs/decisions/0001-*.md`, `docs/decisions/0002-*.md`, `docs/questions/`, and `.build-pipeline/artifacts/architecture-ledger-core.md` are all untouched by this subphase, and that `docs/questions/SEI-11.md` was not created.

### G19 — AC4 frozen-file diff on the FINAL tree

**Discharges:** R4, AC4, I9 on the delivered tree; W2 (evidence part 2). **Spec-gate:** G2 (final execution, mandatory per carried item W2). **Depends on:** G15. **Commit boundary:** run **PRE-commit** (as the last Phase-D step). Its result is commit-agnostic — the base `5c28f22` is a fixed commit, not `HEAD` — so it is also valid post-commit, but the plan requires it pre-commit so that a breach can still be reverted with `git checkout`.

```bash
git diff 5c28f22 -- src/ledger/account.py src/ledger/money.py tests/test_account.py tests/test_money.py
```
**Pass condition:** **empty output**, exit code `0`.
**Capture VERBATIM** (the empty result *and* the exit code) into the BUILD completion report. This is a hard obligation, not a formality: the architecture auditor had no shell, so "diff empty" was an inherited assertion until this step observes it on the final tree.

---

## 7A. Phase E — commit, then the single post-commit check

### G20 — Commit the R16 change

**Discharges:** the commit that spec-gate G7's committed form, the §8 crosswalk, and §10 items 10–11 all refer to. **Depends on:** **G16, G17(a)–(f), G18 and G19 having ALL passed and been captured verbatim.** This is the **only** step in this plan that creates a commit, and it is the **only** point at which the commit boundary is crossed.

**Do not run this step until every Phase-D capture is in the completion report.** Once committed, the §9.4/§9.5 working-tree reverts no longer apply (§9.6).

```bash
git add tests/test_ledger.py
git commit -m "SEI-9: characterise same-account-twice-in-one-entry (R16)"
```

**Constraints on the commit:**
1. **Exactly one file may be staged:** `tests/test_ledger.py`. Do **not** use `git add -A`, `git add .`, or `git commit -a` — any of those would sweep in `.build-pipeline/**` orchestrator bookkeeping, which §2.1 reserves to the orchestrator and not the builder.
2. **Branch:** the commit lands on `red/sei-9-add-a-ledger-aggregate-enforcing-double-entry-across`. **Never on `main`** (`CLAUDE.md` branch policy; §10 item 14). Confirm first with `git rev-parse --abbrev-ref HEAD`.
3. **No push, no PR, no merge** from this step — a human merges (§10 item 14).

**Verify the staged set before committing:**
```bash
git diff --cached --name-only
```
**Pass condition:** exactly one line, exactly `tests/test_ledger.py`. Anything else — unstage it (`git restore --staged <path>`) and re-check before committing.

**After the commit, confirm it contains exactly the one file:**
```bash
git show --stat --name-only --format=%s HEAD
```
**Pass condition:** the subject line plus exactly one path, `tests/test_ledger.py`.

### G21 — G17(a), committed form (the ONLY post-commit check)

**Discharges:** spec-gate G7's committed form — "the R16 commit touches no `src/`". **Depends on:** G20.
**Commit boundary:** **POST-commit only.** Run this **after** G20 and **never before** — pre-commit, `HEAD~1..HEAD` names the two commits that preceded this build (`daaec1c..657aacf`), which *does* contain a `src/` delta and would read as a false failure.

```bash
git diff --stat HEAD~1 HEAD -- src/
```
**Pass condition:** **no output**, exit `0`. After G20, `HEAD~1` is `657aacf` and `HEAD` is the R16 commit, so an empty result proves the R16 **commit** — not merely the working tree — changed zero production source.
**Capture VERBATIM** (the empty result *and* the exit code).

**On failure** (any `src/` line): the commit itself carries a `src/` change, which is a spec §7.1 violation. The working-tree remedies of §9.4 no longer apply — go to **§9.6**.

---

## 8. Coverage matrix — every spec requirement is discharged by at least one step

| Spec req | Tag | Discharged by step(s) |
|---|---|---|
| **R1** named accounts / balanced postings | `[VERIFY]` | G4 (surface), G14(a),(b) (behaviour) |
| **R2** atomic rejection, validate-before-mutate | `[VERIFY]` | G5, G14(a),(b) |
| **R3** trial balance sums to zero | `[VERIFY]` | G14(a) (`test_trial_balance_sums_to_zero`), G14(b) |
| **R4** `Account`/`Money` untouched | `[VERIFY]` | G2, G19 (frozen-file diff), G14(c) (AST import-set test), G14(e) (frozen suites), G18 |
| **R5** `TrialBalance` full six-member surface | `[VERIFY]` | G9, G14(b),(d) |
| **R6** report order = classification (load-bearing) | `[VERIFY]` | G7, G14(d) |
| **R7** `__str__` unprompted alarm (load-bearing) | `[VERIFY]` | G8, G14(d) |
| **R8** kind supplied at `open_account`, owned by `Ledger` | `[VERIFY]` | G4, G14(b),(c) |
| **R9** lifted module stays pure and liftable | `[VERIFY]` | G6, G11 |
| **R10** positive amounts at the ledger boundary | `[VERIFY]` | G5, G14(b) |
| **R11** no signed amount as parallel direction | `[VERIFY]` | G10, G9 (separate debit/credit fields), G14(b) |
| **R12** ADR 0002 terms folded into `CONTEXT.md` | `[VERIFY]` | G12 |
| **R13** every docstring path resolves | `[VERIFY]` | G13 |
| **R14** three ticket-mandated tests exist and are meaningful | `[VERIFY]` | G14(a) plus the `tests/test_ledger.py:75–82` read; G14 inventory |
| **R15** `pytest -q` passes | `[VERIFY]` | G1 (43 baseline), G16 (44 final) |
| **R16** characterise same-account-twice | **`[CHANGE]`** | **G15** (build), G16 + G17 (pre-commit verification), G20 (commit), G21 (post-commit verification) |

| AC | Discharged by step(s) |
|---|---|
| **AC1** open named accounts, post balanced entries | G4, G14(a),(b), G15 |
| **AC2** unbalanced posting rejected, no partial state | G5, G14(a),(b) |
| **AC3** `trial_balance()` returns per-account balances summing to zero | G6, G7, G8, G9, G10, G14(a),(b),(d) |
| **AC4** `Account` / `Money` behaviour unchanged | G2, G19, G14(c),(e), G18 |

| Invariant | Step(s) | Invariant | Step(s) |
|---|---|---|---|
| I1 | G5, G14(b) | I7 | G8, G14(d) |
| I2 | G10 | I8 | G6 |
| I3 | G5, G14(a) | I9 | G2, G19, G14(c) |
| I4 | G14(c) | I10 | G12 |
| I5 | G14(a) | I11 | G4, G14(c) |
| I6 | G7, G14(d) | | |

### Spec §5 gate → plan step crosswalk

| Spec gate | Runs at plan step(s) | Executions required |
|---|---|---|
| spec-gate **G1** (`pytest -q`) | **G1** (baseline, 43) and **G16** (final, 44) | both, verbatim |
| spec-gate **G2** (AC4 frozen-file diff) | **G2** (preflight) and **G19** (final tree) | both; G19 is the W2-mandated one |
| spec-gate **G3** (`.build-pipeline` cited in `src/`) | **G13** | once |
| spec-gate **G4** (`trial_balance.py` import set) | **G6** | once |
| spec-gate **G5** (`CONTEXT.md` fold-in diff) | **G12** | once |
| spec-gate **G6** (prototype scaffolding absent) | **G11** | once |
| spec-gate **G7** (R16 commit touches no `src/`) | **G17(a)** (working-tree form, **pre-commit**) and **G21** (committed form, **post-commit**) | both — the two forms are run at different times, on either side of the G20 commit, and are **never** asserted to hold simultaneously |
| spec-gate **G8** (`git status --short`) | **G18** (**pre-commit**, in the sharper pathspec-scoped form) | once |

**Carried items.** **W1** resolved by statement — spec §4 is the authoritative AC→R map (AC1 → R1, R8; AC3 → R3, R5, R6, R7, R8, R9, R11); the LOCKED architecture is **not** edited, enforced by G18. **W2** discharged by the four verbatim captures at G1, G2, G16, G19. **N1** discharged by G15. **X1** stays **open and is handed to DOCUMENT** with "do not edit `docs/decisions/0002-trial-balance-return-shape.md`" attached; no step here touches `docs/decisions/`, and G18 proves it. **OQ-2, OQ-4, RR-4, P1** are recorded as informational; no step acts on them. **RR-1/RR-2** are accepted residual risks — do not "harden" `_apply` or `accounts()` (spec §7.11).

---

## 9. Rollback and failure handling

### 9.1 Standing rule

A failing `[VERIFY]` step means the code at HEAD does not match what the locked spec says is already true. That is a real finding. It is **never** resolved by editing this plan, editing the spec, editing a locked artifact, or softening a pass condition.

### 9.2 If a `[VERIFY]` step (G1–G14) fails

1. **Stop.** Do not proceed to the next phase. Do not start G15.
2. **Record the failing output VERBATIM** — the exact command, its full stdout, its full stderr, and its exit code — in the BUILD completion report, tagged with the step ID and the spec requirement(s) it discharges. A paraphrase is not a record.
3. **Escalate the requirement from `[VERIFY]` to `[CHANGE]`**, in writing, in the completion report: name the requirement, the command that failed, what was expected, and what was observed.
4. **Remediate minimally, in place.** The smallest edit that makes the stated pass condition true, in the file the requirement already names. Specifically:
   - **No refactor, no rename, no reformat, no reorganisation** anywhere in the same diff.
   - **No new file**, no new module, no new dependency, no tooling (spec §7.16).
   - The remediation must not touch any artifact in §1.4. If the only way to satisfy the requirement is to touch a frozen or locked artifact, **do not do it** — that is §9.3.
   - `CLAUDE.md` requires a test for every behaviour change: if remediation changes behaviour, it needs its own test, and that test raises the expected final count above 44. Say so explicitly in the completion report; never let the count drift silently.
5. **Re-run the failing step, then re-run G1**, to confirm nothing regressed. Record both outputs verbatim.
6. **Then continue** from the failed step in plan order.

### 9.3 Escalate to the orchestrator instead of remediating when

- Satisfying the requirement would require editing `src/ledger/account.py`, `src/ledger/money.py`, `tests/test_account.py`, `tests/test_money.py` (AC4-frozen), either ADR, or `architecture-ledger-core.md` (LOCKED). These are outside the builder's authority — **halt and report**.
- G1 does not report `43 passed` at baseline (HEAD is not the state the spec was written against).
- G3 finds a pre-existing uncommitted change under `src/` or `tests/`.
- A failure implies an approach-level kill trigger from the architecture (KT-A1/KT-A2/KT-A3) or contradicts an ADR. That reopens a settled decision, which this subphase has no authority to do (spec §7.7).

### 9.4 If a Phase-D step (G16–G19) fails

> **Scope: every remedy in this §9.4 is a WORKING-TREE revert and therefore applies PRE-commit only** — i.e. before G20, which is where all of G16–G19 are run anyway (§7.0). `git checkout -- <path>` cannot undo something already committed. If you have already run G20, use **§9.6** instead.
> **First, rule out a false failure.** Before treating any Phase-D result as a defect, check §7.0: several of these checks change shape after a commit (G17(b) → `0`/exit `1`; G17(d) and G18-builder-scoped → empty). If you committed before finishing Phase D, that is a sequencing mistake, not a finding — do not escalate it under §0 or §9.2; recover per §9.6.

- **G16 ≠ 44 passed:** if `43`, the new test is not being collected — check the function name starts with `test_` and sits at module level. If `45` or more, extra tests were added: delete the extras (R16 constraint 2). If any test **fails**, that failure is a genuine finding about the code, **not** a licence to edit `src/`; record it verbatim and go to §9.2 / §9.3.
- **G17(a) shows a `src/` change:** revert it immediately and exactly — `git checkout -- src/` — then re-run G16 and G17. Any `src/` delta in R16's diff is a spec violation (spec §7.1).
- **G17(b) ≠ 1, or G17(c) produces output:** the edit went beyond appending one function. Revert and redo G15 as a clean append — `git checkout -- tests/test_ledger.py`, then re-apply only the G15 block.
- **G18 shows any unexpected path:** revert that path with `git checkout -- <path>` (or delete it if untracked), then re-run G16, G17 and G18 in full.
- **G19 non-empty:** an AC4-frozen file was modified. Revert it exactly — `git checkout 5c28f22 -- <path>` — re-run G16 and G19, and record both the breach and the revert verbatim.

### 9.5 Full rollback of this subphase (PRE-commit)

The subphase's entire source-tree footprint is one appended function in one file. **Before G20**, to abandon it completely:

```bash
git checkout -- tests/test_ledger.py
.venv/Scripts/python.exe -m pytest -q
```
Expected after rollback: `43 passed`, and `git status --porcelain -uall -- . ':(exclude).build-pipeline'` empty. There is no migration, no generated file, and no state to unwind. **After G20 this no longer works** — use §9.6.

### 9.6 If the commit (G20) has already happened

Two situations reach here.

**(i) You committed too early — before finishing G16–G19.** The Phase-D checks now report their post-commit shapes (§7.0). This is a **sequencing mistake, not a defect**; do **not** record it as a finding under §0/§9.2 and do **not** enter rollback or escalation. Recover by un-committing back to a working-tree change and re-running Phase D in order:

```bash
git reset --soft HEAD~1        # commit undone, tests/test_ledger.py back in the index
git restore --staged tests/test_ledger.py   # back to an unstaged working-tree modification
git status --porcelain -uall -- . ':(exclude).build-pipeline'
```
**Expected:** exactly one line, exactly ` M tests/test_ledger.py` — i.e. the exact state G15 leaves behind. Then re-run G16, G17(a)–(f), G18, G19 in order, capture them, and only then re-run G20. Note in the completion report that the commit was rewound and why; `git reset --soft` on a not-yet-pushed branch commit rewrites no shared history.

**(ii) A genuine defect is found after the commit** — e.g. G21 shows a `src/` line, meaning the commit carries production source. Same rewind, then remediate in the working tree:

```bash
git reset --soft HEAD~1
git restore --staged .
git checkout -- src/          # discard the illegitimate src/ change (spec §7.1)
```
Then re-run G16 and the whole of G17, G18, G19 pre-commit, and re-commit per G20. Record the breach, the rewind, and the re-verification **verbatim**.

**Never** use `git reset --hard`, `git push --force`, or `git rebase` to recover here: `--hard` would also destroy the R16 test itself, and the other two touch shared history. **Never** commit to `main` at any point (§10 item 14).

---

## 10. Definition of done for this build

BUILD may be reported complete only when **all** of the following have been **observed and captured, each at the point in the sequence where it is valid**.

> **This is a checklist of observations made over time, not a set of assertions that must all be true at one instant.** Items 1–9 are observed **before** the G20 commit; item 10 *is* the commit; item 11 is observed **after** it; items 12–14 are bookkeeping over the whole run. Because the commit changes what several git commands report (§7.0), demanding that items 7 and 11 hold *simultaneously* would be self-contradictory — item 7's working-tree evidence is by construction consumed by the commit that item 11 verifies. What must hold is that each observation was made, at the point in the sequence where it is valid, and recorded verbatim.

1. **G1** captured verbatim: exit `0`, `43 passed`.
2. **G2** captured verbatim: empty output, exit `0`.
3. **G3** empty.
4. **G4–G14** all passed **with no edit made**. Each has an evidence line in the completion report (file:line for source reads; test name + observed count for behavioural runs).
5. **G15** done: exactly one new test function appended to `tests/test_ledger.py`, docstring naming OQ-3 and stating it pins current deliberate behaviour, asserting all five of R16's numbered facts. No other file touched, no import changed, no existing test modified.
6. **G16** captured verbatim: exit `0`, `44 passed`, zero failed/error/skipped/xfailed, no new warnings.
7. **G17 — observed PRE-commit, while the change is still an uncommitted working-tree modification.** All six sub-checks passed *at that moment*: (a) `git diff --stat HEAD -- src/` empty; (b) exactly `1` added test def; (c) no removed/modified lines; (d) `git status --porcelain -uall -- tests/` showing exactly ` M tests/test_ledger.py`; (e) `OQ-3` present; (f) 16 `def test_` lines. The committed-form `src/` check is **not** part of this item — it is item 11.
8. **G18 — observed PRE-commit.** Builder-scoped showed exactly ` M tests/test_ledger.py` *at that moment*; absolute showed nothing (and the absolute form still shows nothing now).
9. **G19** captured verbatim: empty output, exit `0`.
10. **G20 done:** the R16 change is committed, as **exactly one commit staging exactly one file** (`tests/test_ledger.py`), on the feature branch. `git show --stat --name-only HEAD` lists that one path and nothing else.
11. **G21 — observed POST-commit** (and only post-commit): `git diff --stat HEAD~1 HEAD -- src/` empty, exit `0`, captured verbatim. Together with item 7(a) this discharges spec-gate G7 in both its forms — *sequentially*, on either side of G20, which is the only way both can be true.
12. **Carried items accounted for** per §8: W1 by statement, W2 by the four verbatim captures (G1, G2, G16, G19), N1 by G15, X1 handed to DOCUMENT still open with "do not edit the ADR" attached, OQ-2 / OQ-4 / RR-4 / P1 recorded informational.
13. **Nothing from spec §7 appears in the diff.**
14. **Branch policy honoured:** work stays on `red/sei-9-add-a-ledger-aggregate-enforcing-double-entry-across`; `main` is reached only through a PR a human merges. **Do not commit to `main`.**
