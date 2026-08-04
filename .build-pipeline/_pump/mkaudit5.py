"""Build the cycle-5 (final, cap) BUILD_AUDIT reply payload for the pump cache."""
import json
import pathlib

reply = {
    "verdict": "pass-with-findings",
    "blockers": 0,
    "warnings": 3,
    "notes": 2,
    "reason": (
        "Cycle-5 terminal audit, the FINAL cycle before the build_audit cap of 5. ZERO "
        "BLOCKERS. All four acceptance criteria are satisfied and independently verified; "
        "cold-state 56 passed exit 0; AC4 byte-identical (exit 0); no test removed, renamed "
        "or weakened at any commit on the branch (33 -> 46 test functions, monotonic). W1 IS "
        "GENUINELY CLOSED AT THE ROOT: every hostile amount the auditor could construct -- int "
        "subclass with hostile __neg__/__add__/__radd__/__index__, bool cents, Money subclass, "
        "Mock(spec=Money), duck type, float, Decimal, 10**400, str-subclass currency with "
        "exploding __eq__ -- is rejected BEFORE any mutation with state byte-identical. All 12 "
        "harness mutants KILLED with zero survivors, plus 39 of the auditor's own 52; of the "
        "13 survivors, 9 are provably EQUIVALENT mutants (not gaps). THREE WARNINGS REMAIN, so "
        "the gate is NOT CLEAN, and the next cycle would exceed the cap."
    ),
    "defect_class": (
        "Substantially closed. The unenforced-annotation class is now enforced on "
        "Posting.direction (identity), Posting.amount (type-is Money AND type-is int cents), "
        "and AccountKind (identity) -- all mutation-pinned. ONE field of Posting remains "
        "unenforced: Posting.account. The residual is adversarial-only (it needs a hostile "
        "__hash__/__eq__ key), which is why it is a WARNING and not a BLOCKER, but it is "
        "honestly the same class."
    ),
    "required_fixes": [
        "WARNING-1 (factual error introduced by the commit under audit, cheapest to fix): "
        "_apply's docstring at ledger.py:163 states that a mutant using 'self._balance + "
        "amount' survives BY DESIGN. That exact mutant is KILLED (4 failed) -- amount is "
        "UNSIGNED, so credits would add instead of subtract. The true, narrower claim is that "
        "a SIGNED Money delta survives. As written the docstring is false and actively invites "
        "a sign-flip edit. Correct the claim or delete it.",
        "WARNING-2: Posting.account is the one field of Posting still unenforced, so the apply "
        "loop's self._accounts[posting.account] can raise. A hostile key whose __eq__ returns "
        "True twice then False clears validation and dies mid-apply, leaving Cash at +150 with "
        "one history row and the second leg untouched. Adversarial-only, so not a blocker -- "
        "but it falsifies post()'s claim that 'the apply loop itself cannot raise for any "
        "input that reaches it' and spec R2. Either enforce the field or narrow the claim.",
        "WARNING-3 (four mutation-proven evidence gaps, all shipped-code-correct): "
        "open_account's documented '-> LedgerAccount' return is undefended (a mutant returning "
        "None survives); JournalEntry.postings tuple-ness is undefended (survives as a list, "
        "while the sibling TrialBalance.rows claim IS pinned); a non-default Ledger(currency=) "
        "has ZERO coverage across all 56 tests (hardcoding 'USD' in trial_balance() survives); "
        "and the InvalidAmount OverflowError fix made by this very commit is itself undefended "
        "(reverting it survives).",
    ],
    "details": [
        "=== COLD-STATE GROUND TRUTH === 56 passed, exit 0, fresh process. "
        "ledger.__file__ asserted to resolve to the real worktree source (editable-install "
        "trap avoided); all mutation run with python -B (stale-bytecode trap avoided); all "
        "mutation in place with byte-identical restore. git status --porcelain -- src/ tests/ "
        "empty before and after. HEAD unchanged at 0f52a31.",

        "=== W1 CONFIRMED CLOSED AT THE ROOT === post() now requires type(posting.amount) is "
        "Money AND type(posting.amount.cents) is int. The int-subclass vector (which rode "
        "through as the cents of a GENUINE Money, because Money.__post_init__ uses the looser "
        "isinstance and money.py is AC4-frozen) is rejected before mutation: state unchanged, "
        "is_balanced True, signed row sum 0. _apply is provably non-raising for every input "
        "that clears validation, with the single exception noted in WARNING-2.",

        "=== ALL PRIOR FINDINGS CONFIRMED STILL CLOSED === string direction; "
        "Mock(spec=Direction); duck-typed amount; Mock(spec=AccountKind); non-string and empty "
        "account name; writable Ledger.currency and all four LedgerAccount properties "
        "(read-only); float balanced verdict; __getitem__ absent and prefix key; duplicate "
        "account; unknown account; zero and one posting; currency mismatch at a later leg.",

        "=== MUTATION SWEEP === mutate.py's 12 mutants (7 guard deletions + 5 weakenings): "
        "12/12 KILLED, zero survivors. The auditor's own 52 additional mutants across "
        "trial_balance(), TrialBalance, _apply and further weakenings: 39 KILLED, 13 survived, "
        "of which 9 are provably EQUIVALENT and therefore NOT evidence gaps -- _apply's "
        "signed-Money-delta construction; amount.currency vs _balance.currency; self.currency "
        "vs account_currency (identical by construction, since currency is read-only and every "
        "account is opened with it); 'is not CREDIT' vs 'is DEBIT' in the debit total "
        "(equivalent ONLY because the identity guard is now exact); len<2 -> len<1 (a single "
        "posting can never balance, so it still raises UnbalancedEntry with no state change, "
        "differing only in message); the three _apply else-branch mutants (documented "
        "unreachable, accepted at cycle 3); and balance returning a fresh Money (value "
        "equality). The remaining 4 are the genuine gaps listed in WARNING-3.",

        "=== NO REGRESSION FROM THE FIX === debit-positive/credit-negative preserved; equity "
        "and liability carry credit balances from zero; history append-only and copy-on-read; "
        "accounts() copy-on-read; report order correct across all five kinds with alphabetical "
        "tie-break; signed row sum 0. Whole-branch test-name diff 5c28f22..HEAD is monotonic "
        "33 -> 46 with NO test removed, renamed or weakened at any intermediate commit. "
        "Money(True) is now rejected at the ledger boundary (bool is an int subclass) -- a "
        "deliberate, docstring-covered consequence of the W1 fix; Account.deposit(Money(True)) "
        "still works, an asymmetry forced by AC4's freeze on account.py.",

        "=== AC STATUS === AC1 MET. AC2 MET (validate-before-mutate airtight for every "
        "rejection path with the failing leg in a later position; the sole residual route is "
        "WARNING-2's adversarial hostile key). AC3 MET. AC4 MET -- git diff --exit-code "
        "5c28f22 HEAD on the four frozen files returns exit 0, byte-identical.",

        "=== NOTES === TrialBalance.__str__/_fmt still OverflowError above ~1e308 cents via "
        "cents / 100 -- the identical shape removed from the InvalidAmount message, but "
        "Money.__str__ is AC4-frozen with the same issue, so consistency argues for leaving "
        "it. memo remains unvalidated.",

        "=== CAP REACHED === This was cycle 5 of a build_audit cap of 5 (policy "
        "sha256:7c190b52cf7ed585). The findings are 0 blockers and 3 warnings, none of which "
        "makes an acceptance criterion untrue. The trajectory across cycles was 1 blocker -> 1 "
        "blocker -> 0b/5w -> 0b/3w -> 0b/3w: strictly converging, with every cycle's findings "
        "genuinely closed and mutation-pinned. A sixth cycle would exceed the cap, so this "
        "requires a human decision: accept at 0 blockers with the 3 residual warnings recorded "
        "as follow-on work, or authorise further cycles.",

        "=== TRANSPORT + ASSURANCE DISCLOSURE === Codex unreachable throughout (re-verified "
        "each cycle: no binary on PATH, no MCP tool, no configured server), so the sanctioned "
        "fallback ran every cycle. COMPENSATING CONTROL: across the five cycles, SEVEN "
        "independent adversarial auditors were dispatched on differing lenses, every one a "
        "fresh instance distinct from the code's authors and from each other, and from cycle 3 "
        "onward all were armed with the editable-install and stale-bytecode methodology "
        "warnings so their mutation evidence is sound. Author != auditor held throughout; "
        "cross-model independence did NOT. Evidence that the redundancy was load-bearing: a "
        "single-auditor run at cycle 1 would have MISSED the first blocker (auditor A returned "
        "pass-with-findings, auditor B returned fail).",
    ],
}

path = pathlib.Path(__file__).resolve().parent / "audit-reply-5.json"
path.write_text(json.dumps(reply, indent=2), encoding="utf-8")
print("wrote", path)
