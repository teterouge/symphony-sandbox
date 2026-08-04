"""Build the cycle-2 BUILD_AUDIT reply payload for the pump cache."""
import json
import pathlib

reply = {
    "verdict": "fail",
    "blockers": 1,
    "warnings": 5,
    "notes": 5,
    "reason": (
        "Cycle-2 re-audit: the cycle-1 fix genuinely closed BOTH cycle-1 faces (string "
        "direction now raises TypeError pre-mutation; Ledger.currency is read-only and "
        "survives object.__setattr__ and __dict__ injection) and genuinely closed GAP-1 and "
        "GAP-2 (their mutants are now KILLED). But it did NOT close the defect CLASS, which "
        "is what the engine directive demanded. TWO independent auditors, on different "
        "lenses, converged on the same two residual items, and the orchestrator reproduced "
        "both directly. (1) BLOCKER: Posting.amount is the sibling unenforced annotation -- "
        "post() type-guards direction but not amount, so a non-Money amount passes every "
        "validation pass and detonates INSIDE the apply loop, leaving partial state. (2) The "
        "regression test written for cycle-1's own blocker is THEATER: deleting post()'s "
        "direction guard alone still yields a green suite."
    ),
    "defect_class": (
        "UNCHANGED from cycle 1 and still open: an invariant asserted in prose (here, a "
        "dataclass type annotation) whose enforcing check was never written. Cycle 1 fixed "
        "the 'direction' instance of this class; the 'amount' instance on the SAME dataclass "
        "was left. Closing the class requires type-guarding EVERY field post() consumes, and "
        "validating by the SAME predicate post() actually consumes (identity/membership), "
        "not a weaker one (isinstance)."
    ),
    "required_fixes": [
        "BLOCKER-2: add an isinstance(posting.amount, Money) validation pass in post()'s "
        "validate-before-mutate phase, alongside the direction pass added in cycle 1. Same "
        "shape, same location. This is the sibling instance of the cycle-1 defect class.",
        "WARNING-1 (THEATER, found independently by BOTH cycle-2 auditors and reproduced by "
        "the orchestrator): rewrite test_direction_typo_rejected_without_mutating_state so "
        "it has a VALID Direction first leg, a typo'd LATER leg, and well-typed legs that "
        "balance. Today both its legs are typo'd, so the first _apply raises before anything "
        "mutates -- the exact masking shape the auditor-directed GAP-1 test was written to "
        "remove for currency, never applied to direction. Deleting post()'s direction guard "
        "leaves the suite GREEN at 48 passed. Add the same non-first-leg shape for the new "
        "amount guard.",
        "WARNING-2: validate direction by the predicate post() CONSUMES -- identity against "
        "Direction.DEBIT / Direction.CREDIT -- rather than isinstance. An object whose "
        "__class__ property returns Direction (including the mundane "
        "unittest.mock.Mock(spec=Direction)) passes isinstance, contributes to NEITHER total "
        "so 0 == 0 still balances, and reaches _apply's else mid-loop. Matching the predicate "
        "also makes _apply's else branch genuinely dead rather than 'unreachable' by comment.",
        "WARNING-4: validate each posting's currency against the TARGET ACCOUNT's own "
        "currency, not only against the ledger's. Cycle 1 made Ledger.currency read-only but "
        "did not change WHAT is compared, so the mechanism behind cycle-1's WARNING-2 is "
        "intact and I3's 'provably non-raising apply loop' still rests on an external "
        "invariant rather than on the loop itself.",
        "WARNING-5: export InvalidAmount from src/ledger/__init__.py. post()'s documented "
        "Raises: block names it, but a consumer of the declared public surface cannot catch "
        "it -- while UnbalancedEntry, UnknownAccount and DuplicateAccount all ARE exported. "
        "ADR 0001 chose a domain exception specifically to give callers something to catch.",
        "WARNING-3: broaden the AST import-boundary guard to cover 'import ledger.account', "
        "'from . import account', absolute 'from ledger.account import ...', and "
        "importlib.import_module -- all four bypass it undetected today (carried from "
        "cycle-1 GAP-3, still open).",
    ],
    "details": [
        "=== COLD-STATE GROUND TRUTH === .venv/Scripts/python.exe -m pytest -q -> 48 passed, "
        "exit 0. git status --porcelain -- src/ tests/ empty before and after all probing. "
        "AC4: git diff --exit-code 5c28f22 HEAD on money.py/account.py/test_money.py/"
        "test_account.py -> exit 0, byte-identical. No existing test was modified or deleted "
        "by the fix commit; its only tests/ deletion is two docstring lines narrowing an "
        "overbroad claim.",

        "=== CYCLE-1 FINDINGS CONFIRMED CLOSED (re-executed, not read off the diff) === "
        "String-direction repro now raises TypeError: posting to 'Cash' requires a Direction, "
        "got 'debit'; signed row sum 0, is_balanced True, both histories empty. "
        "Currency reassignment now raises AttributeError: property 'currency' of 'Ledger' "
        "object has no setter. The read-only property also survives object.__setattr__ and "
        "__dict__['currency'] injection. Reaching _currency directly still works and is "
        "correctly judged accepted residual risk RR-1/RR-2, NOT a blocker.",

        "=== BLOCKER 2 (reproduced independently by the orchestrator against pristine HEAD) "
        "=== post() type-guards direction but NOT amount, though Posting.amount: Money is the "
        "same kind of unenforced annotation. A duck-typed amount carrying FLOAT cents passes "
        "all validation passes -- the positive check (0.5 > 0), the account check, the "
        "currency check, and the totals check (100 + 0.5 == 100.5) -- then Money.__post_init__ "
        "raises 'cents must be an int' from INSIDE the apply loop, after the first leg has "
        "already been applied. Orchestrator-executed result: before {'Cash': (0,0), "
        "'Bank Loan': (0,0), \"Owner's Equity\": (0,0)} -> after {'Cash': (100,1), "
        "'Bank Loan': (0,0), \"Owner's Equity\": (0,0)}; STATE UNCHANGED False; is_balanced "
        "False; signed row sum 100 where AC3 requires exactly 0. Public path only -- no "
        "underscore, no __class__ spoof, no monkeypatching. AC2 and AC3 are both untrue on "
        "this path, and architecture I3's 'provably non-raising apply loop' is falsified. "
        "One auditor graded this BLOCKER and the other WARNING; the orchestrator adjudicates "
        "BLOCKER, because it is the SAME class the engine directive ordered closed and it "
        "leaves a permanently unbalanced ledger. A second variant reported: a non-Money "
        "amount whose .cents value differs between post()'s three reads is ACCEPTED outright, "
        "returning a JournalEntry with total_debits 999999 vs total_credits 1000 -- an "
        "unbalanced ledger with no exception at all.",

        "=== BLOCKER 2, plausible-slip variant === Posting('Cash', Direction.DEBIT, 10_000) "
        "-- a bare int instead of Money, an ordinary caller slip -- raises AttributeError: "
        "'int' object has no attribute 'cents'. State IS unchanged (it fails in the first "
        "validation pass), so this variant is not a partial-state defect, but AttributeError "
        "appears nowhere in post()'s documented Raises: block. Recorded as the WARNING half "
        "of the same missing guard.",

        "=== WARNING 1: THEATER IN THE CYCLE-1 REGRESSION TEST (found INDEPENDENTLY by BOTH "
        "cycle-2 auditors, then reproduced by the orchestrator) === Deleting ONLY post()'s "
        "isinstance(posting.direction, Direction) loop, keeping the hardened _apply, leaves "
        "the suite GREEN: orchestrator-executed mutant run -> '48 passed in 0.04s', exit 0, "
        "SURVIVED. test_direction_typo_rejected_without_mutating_state puts an invalid "
        "direction on BOTH legs, so the very first _apply raises before anything mutates; the "
        "test is killed solely by _apply's else, which fires from INSIDE the apply loop. Its "
        "docstring asserts post() rejects 'before mutating anything', which the test does not "
        "prove. Executed consequence against that mutant with a typo'd MIDDLE leg and "
        "balancing well-typed legs: Cash 0.00 -> 100.00 with a history row, is_balanced "
        "False, OUT OF BALANCE by 100.00 USD. The shipped code is correct; the evidence for "
        "it is absent. The author's stash/restore check reverted BOTH halves of the fix at "
        "once, so it only ever proved the conjunction.",

        "=== WARNING 2: isinstance is not the predicate post() consumes === post() validates "
        "with isinstance(x, Direction) but consumes with 'x is Direction.DEBIT' / 'is "
        "Direction.CREDIT'. An object lying about __class__ -- including "
        "unittest.mock.Mock(spec=Direction), verified isinstance True -- passes the guard, "
        "contributes to neither total (0 == 0 balances), and hits _apply's else mid-loop: "
        "signed row sum 10000, is_balanced False, Cash 10000 with one history row. This also "
        "falsifies the two prose claims the FIX ITSELF added: _apply's '# pragma: no cover - "
        "unreachable' and its docstring 'there is no third case'. Fail-closed cases that DID "
        "hold: Direction subclassing is refused by Enum itself; a separate look-alike Enum is "
        "rejected; a stale Direction member across importlib.reload is rejected; __eq__/"
        "__hash__ spoofing is inert because post() compares by identity.",

        "=== WARNING 4: the apply loop is still not provably non-raising === post() validates "
        "each posting's currency against the LEDGER's currency, never against the TARGET "
        "ACCOUNT's own currency. Cycle 1 made Ledger.currency read-only but did not change "
        "what is compared, so the mechanism behind cycle-1's WARNING-2 survives. Executed via "
        "the private _currency (so latent, not live): raised ValueError currency mismatch "
        "from INSIDE the apply loop, Eq 0.00 -> -1.00 EUR with a history row, is_balanced "
        "False.",

        "=== WARNING 3 (carried from cycle-1 GAP-3, still open) === the AST import-boundary "
        "guard matches only ast.ImportFrom with module == 'account'. Mutation adding "
        "'from . import account as _acct; _ = _acct.Account' to ledger.py SURVIVED at 48 "
        "passed; same for 'import ledger.account as _a' and importlib.import_module. Also "
        "noted: ledger.py's module docstring states flatly that 'Account is not imported', "
        "which overstates -- importing InvalidAmount from .account necessarily loads the "
        "module, as the code's own inline comment honestly explains.",

        "=== WARNING 5 === Ledger.post() documents raising InvalidAmount, but "
        "src/ledger/__init__.py does not export it: 'from ledger import InvalidAmount' fails "
        "and it is absent from __all__, while UnbalancedEntry, UnknownAccount and "
        "DuplicateAccount are all exported. A consumer of the declared public surface cannot "
        "catch an exception the public method documents.",

        "=== THEATER DETECTION, POSITIVE RESULTS === Across the two auditors, 20+ mutants "
        "were run in out-of-repo sandboxes covering every other guard in ledger.py and "
        "trial_balance.py (name, kind, duplicate, positive-amount, unknown-account, "
        "debits!=credits, sign mapping, history append, sort key, history copy, "
        "LedgerAccount.currency). ALL were KILLED. GAP-1 and GAP-2 are now genuinely closed: "
        "deleting the currency loop, checking currency on postings[0] only, and deleting the "
        "len(postings) < 2 guard are all KILLED. The ONLY survivors in the entire file are "
        "the two halves of the cycle-1 BLOCKER fix.",

        "=== INDEPENDENT FALSIFICATION ATTEMPTS THAT FAILED (the build genuinely holds here) "
        "=== AC2 across 14 constructed entries with the failing leg never first (zero amount, "
        "negative amount, unknown account, currency mismatch, str/None/AccountKind direction, "
        "unbalanced 3-leg, bare int/float/None amount, unhashable account key, non-Posting "
        "element, str passed as postings): EVERY one raised with zero balance movement, zero "
        "history rows, is_balanced still True. AC3 across 40 randomised books x 200 compound "
        "entries (1-4 legs per side, shuffled leg order, repeated accounts): signed row sum 0 "
        "and is_balanced True in all 8000 entries; never-posted accounts, exactly-zero "
        "balances, same-kind ties and all-legs-on-one-account all report correctly; the empty "
        "ledger renders without crashing. Arithmetic: Money(10**18+1) round-trips exactly, "
        "totals stay int, a 1-cent imbalance at 1e18 is still caught, and NO float appears "
        "anywhere in the balanced-verdict path (float is confined to _fmt display).",

        "=== NOTES (non-blocking, recorded) === LedgerAccount is exported in __all__ but its "
        "__init__ validates nothing, and the instance open_account returns carries a reachable "
        "_apply that unbalances the ledger in one call. post() never validates memo "
        "(post(None, ...) accepted) while open_account validates name. Ledger(currency=...) "
        "is unvalidated: Ledger(''), Ledger(None), Ledger(7) all accepted and propagate into "
        "every account's Money. The narrowed docstring at test_ledger.py:360 still overclaims "
        "for private attributes (cash._kind reorders the report; cash._history.append desyncs "
        "history from balance). Ledger's class docstring says 'plus a journal' though no "
        "journal is stored (correct per spec D8/OQ-2; docstring nit).",

        "=== TRANSPORT + ASSURANCE DISCLOSURE === Codex remains unreachable (independently "
        "re-verified: no binary on PATH, no MCP tool, no configured server), so the sanctioned "
        "fallback ran again. COMPENSATING CONTROL: two independent adversarial auditors on "
        "different lenses, both FRESH instances distinct from cycle 1's auditors and from the "
        "fix's author. Author != auditor holds; cross-model independence does not. The "
        "convergence is itself evidence: both cycle-2 auditors independently found the "
        "unenforced Posting.amount annotation AND the theater in the direction regression "
        "test, and the orchestrator then reproduced both directly. They disagreed only on "
        "severity of the amount finding (BLOCKER vs WARNING); the orchestrator adjudicated "
        "BLOCKER on the grounds that it leaves a permanently unbalanced ledger through a "
        "public path and is the very class the engine ordered closed.",
    ],
}

path = pathlib.Path(__file__).resolve().parent / "audit-reply-2.json"
path.write_text(json.dumps(reply, indent=2), encoding="utf-8")
print("wrote", path)
