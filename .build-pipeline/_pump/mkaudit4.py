"""Build the cycle-4 BUILD_AUDIT reply payload for the pump cache."""
import json
import pathlib

reply = {
    "verdict": "pass-with-findings",
    "blockers": 0,
    "warnings": 3,
    "notes": 3,
    "reason": (
        "Cycle-4 terminal re-audit of the root-cause fix cb86381: ZERO BLOCKERS, all four ACs "
        "hold, cold-state 54 passed exit 0, AC4 byte-identical (exit 0). Every prior vector "
        "re-reproduced adversarially and rejected before mutation, with the offending leg "
        "placed second or third and the remaining legs balancing: string direction, "
        "Mock(spec=Direction), Mock(spec=AccountKind), Mock(spec=Money), duck-typed float "
        "amount, Money subclass with hostile __radd__, Money subclass overriding __post_init__, "
        "Money subclass with a flipping cents property, writable Ledger.currency, float "
        "balanced verdict, __getitem__ absent and prefix key. All 10 harness mutants KILLED "
        "plus 15 of the auditor's own 22; 4 of the 7 survivors are provably EQUIVALENT. NOT "
        "CLEAN: the W1 fix stops ONE TYPE LEVEL short of the root, and that hole is "
        "reproducible with real partial state."
    ),
    "defect_class": (
        "Still one level short. post() now requires type(posting.amount) is Money, correctly "
        "rejecting Money SUBCLASSES -- but Money.__post_init__ validates cents with the looser "
        "isinstance(self.cents, int), the very check this fix rejected one level up. So an int "
        "SUBCLASS rides through as the cents of a GENUINE Money and _apply's negation invokes "
        "its caller-controlled __neg__ inside the apply loop."
    ),
    "required_fixes": [
        "WARNING-1: extend post()'s amount guard to also require type(posting.amount.cents) is "
        "int. Reproduced (orchestrator-confirmed): class Cents(int) with a raising __neg__, "
        "wrapped as Money(Cents(150), 'USD') -- type(amt) is Money is True, cents > 0, currency "
        "OK -- so it clears every validation pass, then RuntimeError escapes post() from inside "
        "the apply loop leaving Cash debited 150 with a history row, Owner's Equity untouched, "
        "is_balanced False, signed row sum 150. This falsifies _apply's own new docstring claim "
        "that it 'cannot raise for any input'. The fix is one line and AC4-safe (stays in "
        "ledger.py; money.py must not be touched).",
        "WARNING-2: the _apply rewrite -- half the W1 fix -- has ZERO test coverage. Restoring "
        "the exact pre-cb86381 body leaves the suite at 54 passed. Once the amount guard is "
        "exact, both the old and new bodies are safe, so the rewrite is defence-in-depth that "
        "is unreachable by construction. Do NOT fake coverage of unreachable code: document it "
        "as deliberate, with its mutant surviving BY DESIGN, exactly as _apply's else branch "
        "already is.",
        "WARNING-3: open_account's string-type guard is unpinned. Weakening "
        "'if not isinstance(name, str) or not name:' to 'if not name:' leaves 54 passed; "
        "open_account(123, AccountKind.ASSET) would then be accepted and trial_balance() would "
        "later die comparing int to str in its sort key. test_open_account_rejects_empty_name "
        "only covers the empty string. Add a test with a truthy NON-STRING name.",
    ],
    "details": [
        "=== COLD-STATE GROUND TRUTH === 54 passed exit 0, reproduced 4x across the session. "
        "git status --porcelain -- src/ tests/ empty before and after; all source restored "
        "byte-identical after every mutant. Both methodology traps cleared: ledger.__file__, "
        "ledger.ledger.__file__ and ledger.trial_balance.__file__ all asserted to resolve into "
        "the real worktree, and every probe run with python -B.",

        "=== WARNING 1, REPRODUCED INDEPENDENTLY BY THE ORCHESTRATOR === class Cents(int) with "
        "a raising __neg__; Money(Cents(150), 'USD') satisfies type(amt) is Money (True), "
        "amt.cents > 0 (True), while type(amt.cents) is int is FALSE. Posted as the second leg "
        "of a balanced two-leg entry: RuntimeError escapes post(); before {'Cash': (0,0), "
        "\"Owner's Equity\": (0,0)} -> after {'Cash': (150,1), \"Owner's Equity\": (0,0)}; "
        "STATE UNCHANGED False; is_balanced False; signed row sum 150. Graded WARNING not "
        "BLOCKER on the established bar: no AC as worded is violated (the entry is balanced and "
        "fails for an unrelated reason) and it needs an adversarial int subclass no realistic "
        "caller writes -- the same bar at which cycle 3 rated the identical Money-subclass "
        "finding a warning. What IS unambiguously false is the commit's claim to have closed "
        "the class AT THE ROOT.",

        "=== WARNING 2 === restoring the exact pre-cb86381 _apply body (signed = "
        "Money(-amount.cents, amount.currency); self._balance = self._balance + signed) leaves "
        "54 passed exit 0. No test distinguishes the new _apply from the old, so "
        "type(posting.amount) is Money is doing all the real work. This also corrects a "
        "tempting misreading: the rewrite did NOT introduce WARNING 1 -- the old body negated "
        "amount.cents too -- but neither did it close it.",

        "=== WARNING 3 === weakening open_account's name guard to 'if not name:' leaves 54 "
        "passed. The neighbouring kind guard has a dedicated test for exactly this "
        "'fail loudly here, not with a bare error later' failure mode; the name guard does not.",

        "=== MUTATION SWEEP === the 10 known mutants all KILLED with byte-identical restore. Of "
        "22 further mutants (trial_balance ordering/sign, TrialBalance float paths, __getitem__ "
        "contract, _apply sign convention and history, plus weakenings), 15 KILLED. Of the 7 "
        "survivors, 4 are provably EQUIVALENT (rows annotation only; len<2 -> len<1, since a "
        "single posting can never balance once zero amounts are rejected; ledger-vs-account "
        "currency, identical because Ledger.currency is read-only) and are not gaps; the other "
        "3 are the warnings above.",

        "=== NO REGRESSION === sign conventions verified correct (debit positive, credit "
        "negative; credit balances on equity and liability behave); _apply correctly takes "
        "currency from self._balance.currency rather than the caller's amount; history "
        "append-only and copy-on-read. Mutants flipping the sign convention, swapping "
        "debit/credit columns, dropping the history append and reversing report order were all "
        "KILLED. Whole-branch test diff 5c28f22..HEAD: 33 test functions, all net additions, "
        "none removed or renamed. The only intra-test deletions are in dfc4e0e/9b2675e and are "
        "strict HARDENING (the AST import-boundary guard grew from one spelling to five; the "
        "direction test moved its typo'd leg off position 0). cb86381 itself is pure test "
        "addition, 199 insertions and 0 deletions.",

        "=== AC STATUS === AC1-AC4 all hold as literally worded. AC4 gate: git diff "
        "--exit-code 5c28f22 HEAD on the four frozen files -> exit 0, no output; money.py and "
        "account.py are genuinely frozen.",

        "=== NOTES === post()'s Raises: claim that a non-positive amount yields InvalidAmount is "
        "false past ~1e308: Money(-10**400) raises OverflowError out of Money.__str__ while "
        "formatting the error message (entry still rejected atomically; cosmetic). "
        "Adversarial-only and recorded, not counted: object.__setattr__ bypass of frozen Money; "
        "a duck-typed non-Posting with mutating .amount/.account properties (postings element "
        "type is unchecked); a str-subclass currency whose __ne__ always returns False -- each "
        "needs the caller to deliberately defeat a language guarantee. Every other prose claim "
        "checked is TRUE, including the arithmetic asserted in test docstrings.",

        "=== TRANSPORT + ASSURANCE DISCLOSURE === Codex unreachable (re-verified); sanctioned "
        "fallback ran. The auditor was a fresh instance, distinct from every prior cycle's "
        "auditors and from the fix's author, and was armed with both the editable-install and "
        "stale-bytecode methodology warnings so its mutation evidence is sound. Author != "
        "auditor holds; cross-model independence does not.",
    ],
}

path = pathlib.Path(__file__).resolve().parent / "audit-reply-4.json"
path.write_text(json.dumps(reply, indent=2), encoding="utf-8")
print("wrote", path)
