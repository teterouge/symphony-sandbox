"""Build the cycle-3 BUILD_AUDIT reply payload for the pump cache."""
import json
import pathlib

reply = {
    "verdict": "pass-with-findings",
    "blockers": 0,
    "warnings": 5,
    "notes": 5,
    "reason": (
        "Cycle-3 terminal re-audit: ZERO BLOCKERS. Two independent auditors on different "
        "lenses both confirm AC1-AC4 are met, both cycle-1 and cycle-2 blockers are closed by "
        "real guards, and the cycle-2 theater warning is genuinely closed. Cold-state 49 "
        "passed exit 0; AC4 byte-identical (exit 0); no existing test silently weakened. A "
        "correct in-place mutation sweep kills all 7 post() guards and 28+ further mutants "
        "across trial_balance/TrialBalance/_apply/open_account. Exhaustive atomicity probing "
        "(16 distinct raise paths, failing leg never first, remaining legs balancing) found "
        "NO partial state, and 200 accounts x 300 random compound entries produced signed row "
        "sum exactly 0 every time. The build genuinely holds. NOT CLEAN, however: 5 warnings "
        "remain, of which two are incomplete generalizations of the very defect class the "
        "engine ordered closed, and three are fixes that no test pins -- reverting them leaves "
        "the suite green."
    ),
    "defect_class": (
        "Same class, third appearance, now in its weakest form: an invariant enforced for one "
        "member of a pair but not its sibling, and fixes that are not pinned by a test that "
        "dies when the fix is reverted. post() now type-guards amount with isinstance, which "
        "by definition admits subclasses whose arithmetic the caller controls -- so the apply "
        "loop is still not STRUCTURALLY non-raising. open_account still uses isinstance for "
        "AccountKind, the exact check cycle 2 replaced for Direction. And the identity fix, "
        "the integer-verdict rule and __getitem__'s KeyError contract have no pinning test."
    ),
    "required_fixes": [
        "WARNING-1 (root-cause fix preferred): make the apply loop STRUCTURALLY non-raising "
        "rather than non-raising by assumption. isinstance(posting.amount, Money) admits "
        "subclasses; a Money subclass overriding __post_init__ (skipping the int check) or "
        "defining __radd__ (which takes reflected-operand priority, since Money defines none) "
        "raises from INSIDE the apply loop, leaving partial state -- reproduced by BOTH "
        "auditors: Cash debited 100 with a history row, is_balanced False. Close it at the "
        "root: compute the signed delta into a local int and construct a fresh Money, and/or "
        "require type(posting.amount) is Money. This is the last live route by which AC2 can "
        "be made untrue.",
        "WARNING-2: apply the identity-not-isinstance fix to the SIBLING enum. open_account "
        "still uses isinstance(kind, AccountKind), so open_account('Cash', "
        "Mock(spec=AccountKind)) is ACCEPTED and trial_balance() then raises a bare "
        "KeyError(<Mock>) -- precisely the failure open_account's own docstring says its guard "
        "exists to prevent. Same shape as the Direction fix.",
        "WARNING-3 (pinning): add a test that dies when the direction guard is reverted from "
        "identity to isinstance. Today that revert leaves the suite at 49 passed, because the "
        "only direction test uses the string 'credit', which plain isinstance also rejects. "
        "_apply's docstring explicitly names Mock(spec=Direction) as the thing the identity "
        "check exists to stop, and nothing in tests/ ever constructs one.",
        "WARNING-4 (pinning): add a test pinning the INTEGER-arithmetic balanced verdict. "
        "Three float mutants of TrialBalance.is_balanced / total_debits all survive at 49 "
        "passed. Executed wrong answer they produce: debits 1000000000000000000 vs credits "
        "1000000000000000001 (off by one cent) -> integer verdict False (correct, alarm "
        "fires), float verdict True (reports a broken book as balanced). Spec R3 and the repo "
        "rule 'Money is always integer minor units. Never floats.' have zero mechanical "
        "defence in the suite.",
        "WARNING-5 (pinning): add a test for TrialBalance.__getitem__'s absent-key contract. "
        "Spec R5 requires KeyError when absent; two mutants survive at 49 passed -- returning "
        "None instead of raising, and matching by startswith so tb['Cas'] returns 700 instead "
        "of raising. No test ever indexes a TrialBalance with an absent or partial name.",
    ],
    "details": [
        "=== COLD-STATE GROUND TRUTH === .venv/Scripts/python.exe -m pytest -q -> 49 passed, "
        "exit 0. git status --porcelain -- src/ tests/ empty before and after all mutation "
        "work; worktree restored byte-identical. Both auditors independently asserted "
        "ledger.__file__ resolves inside the intended tree before trusting any result.",

        "=== METHODOLOGY DEFECT FOUND AND CORRECTED IN THE AUDIT ITSELF (orchestrator) === "
        "`ledger` is installed EDITABLE: .venv/Lib/site-packages/__editable__.ledger-0.1.0.pth "
        "pins the import to the ABSOLUTE worktree path. Copying src/ to a sandbox, mutating "
        "the copy and running pytest there therefore imports the REAL, UNMUTATED source -- the "
        "mutant never loads, the suite is always green, and every 'SURVIVED' so produced is an "
        "ARTIFACT. Earlier cycles (including one orchestrator probe) produced exactly this "
        "artifact. A correct in-place harness was written at .build-pipeline/_pump/mutate.py "
        "(mutates the real file, restores via git checkout, refuses to run on a dirty tree, "
        "asserts byte-identical restore) and all cycle-3 mutation results use it. IMPORTANT "
        "CONSEQUENCE: the cycle-2 'theater' finding was RE-VERIFIED by the sound method and is "
        "CONFIRMED REAL -- at dfc4e0e, deleting only post()'s direction guard left 48 passed. "
        "A second methodology trap was found by an auditor: same-byte-length in-place mutants "
        "can be masked by a stale __pycache__, since CPython validates .pyc on (mtime_seconds, "
        "size); a same-size edit within one second silently reuses old bytecode. mutate.py is "
        "safe because it deletes whole blocks, but any future harness must purge __pycache__ "
        "or run with -B.",

        "=== PRIOR BLOCKERS CONFIRMED CLOSED (re-executed, invalid leg in a LATER position "
        "with the remaining legs balancing so the totals check cannot mask the result) === "
        "cycle-1 string direction -> TypeError, state clean, signed row sum 0. cycle-2 "
        "duck-typed SimpleNamespace(cents=0.5) with totals reconciling 100+0.5==100.5 -> "
        "TypeError requires a Money amount, state clean, sum 0. Mock(spec=Direction) (where "
        "isinstance is True) -> TypeError, state clean, sum 0. ledger.currency reassignment -> "
        "AttributeError, no setter.",

        "=== MUTATION SWEEP, CORRECT METHOD === All 7 post() guards KILLED (direction "
        "identity, amount isinstance, positive-amount, unknown-account, per-account currency, "
        "len<2, debits!=credits). Plus open_account name/kind/duplicate, _apply DEBIT "
        "sign-flip and history-append, trial_balance ordering-dropped, name-tie-break, "
        "enum-order->alphabetical, debit/credit column swap, max(c,0) clamp: all KILLED. "
        "Killing-test attribution verified INDIVIDUALLY: the currency pass is killed by "
        "test_currency_mismatch_rejected_when_invalid_leg_is_not_first (not the both-EUR "
        "test), len<2 by test_zero_postings_rejected (not the single-posting test), and the "
        "REWRITTEN direction test now kills post()'s guard with _apply's else intact. "
        "GAP-1, GAP-2 and the cycle-2 theater warning are all genuinely closed.",

        "=== WARNING 1: the apply loop is still not STRUCTURALLY non-raising === "
        "isinstance(posting.amount, Money) admits subclasses. Money defines no __radd__, so a "
        "subclass defining one gets reflected-operand priority in self._balance + signed. "
        "Executed: RuntimeError raised from INSIDE the apply loop, Cash left at 100 with one "
        "history row, Loan and Eq untouched, is_balanced False, OUT OF BALANCE by 1.00 USD. A "
        "second vector: a subclass overriding __post_init__ to skip the 'cents must be an int' "
        "check passes the type guard, the positive check, the currency check and the totals "
        "check (100+0.5==100.5), then Money.__add__ raises mid-loop. Both auditors found this "
        "independently and both graded it WARNING rather than BLOCKER, on the grounds that -- "
        "unlike a bare string or a plain SimpleNamespace, which honored every contract that "
        "existed -- it requires the caller to deliberately override and discard Money's own "
        "documented invariant. The orchestrator concurs with WARNING, while noting this is the "
        "third appearance of the same class and should be closed at the root.",

        "=== WARNING 2: sibling enum not covered by the identity fix === open_account still "
        "uses isinstance(kind, AccountKind). Executed: open_account('Cash', "
        "Mock(spec=AccountKind)) is ACCEPTED, and trial_balance() then raises "
        "KeyError(<Mock spec='AccountKind'>) -- exactly the 'bare KeyError later, in "
        "trial_balance()' that open_account's docstring says the guard prevents. The "
        "docstring's literal claim (about open_account('Cash', 'asset')) remains true; the "
        "class fix is simply incomplete across siblings.",

        "=== WARNINGS 3-5: fixes and contracts that no test pins === (3) Reverting the "
        "direction guard from identity to isinstance leaves the suite at 49 passed, because "
        "the only direction test uses the string 'credit' which isinstance also rejects; "
        "nothing in tests/ ever constructs the Mock(spec=Direction) that _apply's docstring "
        "names. Under that revert, Mock(spec=Direction) on leg 2 leaves Cash debited 10000 "
        "with one history row and is_balanced False. (4) Three float mutants of is_balanced / "
        "total_debits all survive at 49 passed; at 1e18 cents an off-by-one-cent book is "
        "reported BALANCED under float and correctly UNBALANCED under the shipped integer "
        "path. (5) __getitem__ returning None instead of raising, and matching by startswith "
        "(so tb['Cas'] returns 700), both survive at 49 passed. In all three the SHIPPED code "
        "is correct and the EVIDENCE is absent.",

        "=== FALSIFICATION ATTEMPTS THAT FAILED -- the credible negative result === Atomicity "
        "across 16 distinct raise paths, each with the failing leg NOT first and the remaining "
        "legs balancing (string/foreign-enum/None direction, SimpleNamespace/int amount, "
        "Money(0)/Money(-n), unknown account, unhashable account name, EUR on leg 2, totals "
        "mismatch, missing .direction/.amount/.account, non-iterable postings, generator "
        "raising mid-iteration): ALL 16 moved no balance, appended no history row, and left "
        "is_balanced True. trial_balance() could not be made to lie via zero balances, "
        "never-posted accounts, same-kind ties, or the credit-column split -- asset/expense "
        "land in debit, liability/equity/income in credit, values exact against "
        "LedgerAccount.balance. 200 accounts x 300 random 2-6-leg compound entries (amounts to "
        "1e9): signed row sum exactly 0, totals 179,211,868,780 on both sides, kind order "
        "monotone, name tie-break monotone within kind, zero rows disagreeing with their "
        "account balance. 1e18-cent magnitudes stayed int throughout the verdict path; a "
        "100-leg alternating-direction entry on one account was exact with 100 history rows. "
        "State corruption via returned objects through the PUBLIC surface: balance/kind/name/"
        "currency assignment and del all raise AttributeError, history() returns a copy, "
        "accounts() list mutation is inert, and TrialBalance/TrialBalanceRow/Money/"
        "JournalEntry/Posting are all frozen -- no public-surface desync exists. ADR 0002 "
        "under stress: order derived from enumerate(AccountKind) with a total (kind, name) "
        "key; __str__ announces out-of-balance unprompted including one cent on 1e17; "
        "str(TrialBalance(rows=())) renders without crashing.",

        "=== DOCSTRING TRUTHFULNESS (cycle 2 caught the previous fix falsifying its own prose) "
        "=== Every claim checked and TRUE this time: the module docstring's import-boundary "
        "and validate-before-mutate statements, post()'s seven-check ordering (matches the "
        "code exactly, in order) and full Raises: block, _apply's identity-check and 'no third "
        "case' claims, AccountKind's 'order cannot drift from the enum', and both new tests' "
        "arithmetic claims. Referenced ADRs exist.",

        "=== AC STATUS === AC1 MET. AC2 MET for every ordinary path (16/16 rejection paths "
        "leave zero partial state); the only residual route is WARNING-1's deliberately "
        "misbehaving Money subclass. AC3 MET (signed row sum 0 across 60,000 randomised "
        "postings; ordering, tie-break and column-split mutants all killed). AC4 MET -- git "
        "diff --exit-code 5c28f22 HEAD on the four frozen files returns exit 0, byte-identical. "
        "Across 277e2f6..HEAD tests/test_ledger.py is +239/-5 with no test removed or renamed "
        "and no assertion removed; the deletions are docstring rewrites plus exactly the two "
        "auditor-sanctioned test rewrites.",

        "=== NOTES === (a) _apply's unreachable else has no direct test; its mutant survives, "
        "which CONFIRMS rather than contradicts the documented unreachability, since post()'s "
        "direction guard is killed independently. (b) GOVERNANCE DIVERGENCE: exporting "
        "InvalidAmount from __init__.py (the cycle-2 remediation of WARNING-5) conflicts with "
        "the LOCKED spec §7 item 14, which lists re-exporting it as explicitly out of scope. "
        "An auditor-directed fix overrode a locked spec exclusion; flagged for the human "
        "rather than silently kept. InsufficientFunds remains unexported. (c) STALE GATE: "
        "spec §5 G1's pass condition still reads '44 passed'; actual is 49. The 'never fewer "
        "than 43' clause holds, so substantively fine, but the literal gate no longer matches. "
        "(d) post()'s currency error says 'ledger is {self.currency}' while comparing against "
        "the target ACCOUNT's currency; indistinguishable today, but a test pins the wording "
        "via match=, so per-account currencies would later make the message misreport. "
        "(e) post() accepts any Sequence[Posting] without checking element type; a duck-typed "
        "posting whose .direction is a property returning different values across the "
        "validation and apply reads defeats validate-before-mutate -- contrived, and inherent "
        "to any validate-then-use design.",

        "=== TRANSPORT + ASSURANCE DISCLOSURE === Codex remains unreachable (re-verified: no "
        "binary on PATH, no MCP tool, no configured server), so the sanctioned fallback ran "
        "again. COMPENSATING CONTROL: two fresh independent adversarial auditors on different "
        "lenses, both distinct from every prior cycle's auditors and from the fix authors, "
        "both armed with the editable-install methodology warning so their mutation results "
        "are sound. Author != auditor holds; cross-model independence does not.",
    ],
}

path = pathlib.Path(__file__).resolve().parent / "audit-reply-3.json"
path.write_text(json.dumps(reply, indent=2), encoding="utf-8")
print("wrote", path)
