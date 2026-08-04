"""Build the cycle-6 BUILD_AUDIT reply payload (cap cycle) for the pump cache."""
import json
import pathlib

reply = {
    "verdict": "pass-with-findings",
    "blockers": 0,
    "warnings": 1,
    "notes": 1,
    "reason": (
        "Cycle-6 terminal audit: ZERO BLOCKERS. No acceptance criterion is untrue and the "
        "product is not broken via any plausible caller path. Cold-state 61 passed exit 0; "
        "AC4 byte-identical (exit 0); no test removed, renamed or weakened at any commit on "
        "the branch (tests/ is +1194/-0 overall, and the one commit with removed test lines "
        "STRENGTHENED those two tests). All 14 harness mutants KILLED with zero survivors, "
        "plus 24 of the auditor's own 28; all 4 survivors classified EQUIVALENT or NOTE-level "
        "with reasoning. W1, W2 and W3 from cycle 5 are all genuinely closed, verified by "
        "execution rather than by reading the diff. ONE WARNING remains, so the clean-gate is "
        "not satisfied and the build_audit cap of 5 is exhausted -> ESCALATE to human."
    ),
    "required_fixes": [
        "WARNING-1 (documentation truthfulness, adversarial-only reachability): post() "
        "type-enforces every FIELD of Posting but never enforces that each element IS a "
        "Posting. It is annotated Sequence[Posting] and re-reads .account, .direction and "
        ".amount on each of the eight validation passes and again in the apply loop. A "
        "non-Posting object exposing those three names as PROPERTIES whose values change "
        "between reads therefore clears all eight checks and then breaks the apply loop, "
        "leaving partial state. Fix by either adding a type(posting) is Posting check (or "
        "binding each attribute once into locals up front), OR by amending the two docstrings "
        "and the pragma to scope the claim to genuine Posting instances. The code is "
        "defensible; the CLAIM is what is false.",
    ],
    "details": [
        "=== COLD-STATE GROUND TRUTH === 61 passed, exit 0, fresh process. HEAD 440207c "
        "unchanged. git status --porcelain -- src/ tests/ empty before and after; both "
        "harnesses asserted byte-identical restore. Methodology traps cleared: ledger.__file__ "
        "and ledger.ledger.__file__ both asserted to resolve into the real worktree source, "
        "and every run used python -B.",

        "=== W1 CLOSED === both halves verified by RUNNING the mutants. The unsigned "
        "self._balance + amount form is KILLED (5 failed); the signed-through-Money.__add__ "
        "form SURVIVES and is genuinely EQUIVALENT (both operands already share "
        "self._balance.currency, and .cents is exact-int by post()'s guarantee, so "
        "Money.__add__ reduces to the same int add). The corrected docstring claim is now TRUE.",

        "=== W2 CLOSED === reproduced independently with a str subclass carrying a "
        "call-counting __eq__ and a __hash__ returning hash('Cash'): now rejected with "
        "TypeError: posting requires a str account, and ZERO partial state -- both balances "
        "0.00 USD, both histories empty.",

        "=== W3 CLOSED === all four evidence gaps pinned. open_account returning None -> "
        "KILLED. JournalEntry.postings as a list, and dropping tuple(postings) -> KILLED. "
        "Hardcoding 'USD' in trial_balance(), in open_account, AND in LedgerAccount.__init__ "
        "-> all KILLED, so non-default currency is genuinely covered now. The "
        "InvalidAmount/OverflowError test is sound: -(10**400) genuinely overflows "
        "int.__truediv__.",

        "=== MUTATION SWEEP === the 14 harness mutants: 14/14 KILLED, zero survivors, "
        "reproduced independently. The auditor's own 28 mutants across post(), open_account(), "
        "_apply, trial_balance(), LedgerAccount and TrialBalance: 24 KILLED, 4 SURVIVED, every "
        "survivor classified. EQUIVALENT: (a) _apply signed-via-Money.__add__ (the documented "
        "one); (b) post() comparing currency to self.currency instead of account_currency -- "
        "provably identical for every reachable state, since LedgerAccount is only ever built "
        "inside open_account with self.currency; (c) trial_balance() taking row currency from "
        "self.currency instead of a.currency, same reasoning. NOTE-level near-equivalent: "
        "(d) len(postings) < 2 -> < 1 -- rejection and no-partial-state survive in every case; "
        "it diverges only in message text for a single valid posting, plus an exception-type "
        "flip (UnbalancedEntry -> InvalidAmount, both ValueErrors) in the single-zero-amount "
        "corner. Deleting that guard outright IS killed, so its actual purpose is pinned.",

        "=== WARNING 1, three executed reproductions, each leaving partial state === "
        "(A) a duck-typed posting whose .account flips on the 4th read -> KeyError('Nope'), "
        "Equity credited -100 while Cash is untouched, and trial_balance().is_balanced is "
        "False (0 debits vs 100 credits) -- the ledger is left permanently out of balance. "
        "(B) .direction flips on the 4th read -> TypeError raised FROM THE else BRANCH THAT IS "
        "MARKED '# pragma: no cover - unreachable', Equity -100, Cash untouched. "
        "(C) .amount flips on the 6th read to a Money with int-subclass .cents -> "
        "ArithmeticError from -amount.cents, Equity +100, Cash untouched. Control: a STABLE "
        "duck-typed posting posts correctly, so only the shifty-property variant is affected. "
        "Claims specifically falsified: post()'s 'the apply loop itself cannot raise for any "
        "input that reaches it'; _apply's 'Once post()'s validation has passed, this method "
        "cannot raise for any input' and 'there is no third case'; the "
        "'# pragma: no cover - unreachable' marker; and spec I3's 'provably non-raising apply "
        "loop'. Graded WARNING not BLOCKER: it needs a caller to hand post() a STATEFUL FAKE "
        "whose attribute reads change between calls -- not a path a real caller plausibly "
        "takes, and real Posting objects are frozen dataclasses, so the claim holds for every "
        "plausible input. It clears the WARNING bar rather than NOTE because it is a "
        "demonstrably false DOCUMENTED CLAIM (the same class as cycle-5's W1, which was "
        "treated as a warning), because the code's own stated threat model explicitly includes "
        "duck-typed stand-ins (it defends against them for Money), and because nothing here "
        "defeats a language guarantee -- properties are ordinary Python.",

        "=== REGRESSION + ACs === sign conventions correct (asset/expense debit-positive; "
        "liability/equity/income credit-positive; signed row sum 0); history append-only and "
        "copy-on-read intact (mutating the returned list is a no-op); accounts() copy-on-read "
        "intact; report order follows AccountKind declaration order with alphabetical "
        "tie-break (both mutants KILLED); a EUR ledger is correct end to end. AC1, AC2, AC3 "
        "verified. AC4: git diff --exit-code 5c28f22 HEAD on the four frozen files -> no "
        "output, exit 0.",

        "=== DOCSTRING TRUTHFULNESS (the most-repeated finding across all six cycles) === "
        "post()'s validation-order list is EIGHT checks and matches the code's block order "
        "item-for-item: >=2 postings -> direction -> amount type -> positive -> account str -> "
        "account open -> currency -> totals. The Raises: block is accurate for all five types. "
        "Module docstring, AccountKind, open_account (including the isinstance-vs-identity "
        "rationale) and _apply's corrected equivalent-mutant paragraph all check out. Exactly "
        "ONE claim does not: the 'cannot raise' claim in WARNING 1.",

        "=== CAP EXHAUSTED -> ESCALATE === This was cycle 6 against a build_audit cap of 5 "
        "(policy sha256:7c190b52cf7ed585). Trajectory across cycles: 1 blocker -> 1 blocker -> "
        "0b/5w -> 0b/3w -> 0b/3w -> 0b/1w. Strictly converging, with every cycle's findings "
        "genuinely closed and mutation-pinned, and no repeated-identical-blocker thrash. The "
        "residual is a single documentation-truthfulness defect with adversarial-only "
        "reachability. HUMAN DECISION REQUIRED: accept at 0 blockers with the residual warning "
        "recorded as follow-on work, or authorise further cycles.",

        "=== TRANSPORT + ASSURANCE DISCLOSURE === Codex unreachable throughout all six cycles "
        "(re-verified: no binary on PATH, no MCP tool in the registry, no configured server), "
        "so the sanctioned fallback ran every cycle. COMPENSATING CONTROL: EIGHT independent "
        "adversarial auditors across the six cycles, each a fresh instance distinct from the "
        "code's authors and from one another, and from cycle 3 onward all armed with the "
        "editable-install and stale-bytecode methodology warnings so their mutation evidence "
        "is sound. Author != auditor held throughout; cross-model independence did NOT, and "
        "assurance is REDUCED accordingly. Evidence the redundancy was load-bearing: at cycle "
        "1 a single-auditor run would have MISSED the first blocker (auditor A returned "
        "pass-with-findings; auditor B returned fail).",
    ],
}

path = pathlib.Path(__file__).resolve().parent / "audit-reply-6.json"
path.write_text(json.dumps(reply, indent=2), encoding="utf-8")
print("wrote", path)
