"""Build the cycle-1 BUILD_AUDIT reply payload for the pump cache."""
import json
import pathlib

reply = {
    "verdict": "fail",
    "blockers": 1,
    "warnings": 3,
    "notes": 8,
    "reason": (
        "Cycle-1 terminal BUILD_AUDIT FAILS on 1 BLOCKER, independently reproduced by the "
        "orchestrator. post() never validates that Posting.direction is a Direction. A value "
        "that is neither DEBIT nor CREDIT falls into NEITHER total, so the debits==credits "
        "check passes trivially (0==0); but LedgerAccount._apply uses an else-fallback that "
        "treats every non-DEBIT value as a CREDIT. The entry is ACCEPTED, both legs are "
        "credited, and the ledger is left PERMANENTLY out of balance. This falsifies AC1 "
        "(an unbalanced entry is posted), AC3 (per-account balances no longer sum to zero) "
        "and spec R3 verbatim (signed sum is exactly 0 for any ledger state reachable "
        "through post() alone). Cold-state validation itself is GREEN (44 passed, exit 0) "
        "and AC4 is byte-proven, which is exactly why this slipped: no test passes a "
        "non-enum direction. Route back to BUILD to fix the defect CLASS, not the finding."
    ),
    "defect_class": (
        "An invariant asserted in prose whose enforcing check was never written. post() "
        "trusts Posting.direction's TYPE; _apply trusts that ledger currency and account "
        "currency agree. open_account already isinstance-checks its enum (AccountKind) "
        "precisely to fail loudly; the identical check on the OTHER enum (Direction) was "
        "never written. Fix both faces of the class, plus the silent else-fallback that "
        "converts a type error into a wrong answer."
    ),
    "required_fixes": [
        "BLOCKER-1: validate Posting.direction is a Direction member inside post()'s "
        "validate-before-mutate phase (before ANY mutation), raising TypeError, mirroring "
        "open_account's existing isinstance guard on AccountKind.",
        "BLOCKER-1 (class): remove the silent else-fallback in LedgerAccount._apply so a "
        "non-Direction value can never be silently coerced into a credit; make the "
        "direction-to-sign mapping explicit and total over Direction.",
        "WARNING-2: make Ledger.currency read-only (property, no setter). Both auditors "
        "independently found that reassigning it lets the apply loop raise MID-ENTRY and "
        "leave real partial state, falsifying architecture NFR-1's stated proof that the "
        "apply loop cannot raise, and breaching AC2/I3/R2.",
        "GAP-1 (now auditor-directed, in scope): add a discriminating test -- a MIXED-"
        "currency entry whose invalid leg is NOT first -- asserting the ledger's own error "
        "message and a clean post-state. The currency pass is currently unfalsifiable: "
        "deleting it entirely still yields a green suite.",
        "GAP-2 (now auditor-directed, in scope): add an isolating assertion that "
        "post('empty', []) is refused by the len(postings) < 2 guard specifically. "
        "Deleting that guard currently still passes the whole suite.",
        "Add regression tests for BLOCKER-1 and WARNING-2 that FAIL against current HEAD.",
    ],
    "details": [
        "=== COLD-STATE GROUND TRUTH === .venv/Scripts/python.exe -m pytest -q -> 44 passed, "
        "exit 0. git status --porcelain -- src/ tests/ empty before and after all probing. "
        "Spec gates G1-G8 independently re-run, all pass. The suite is GREEN and still "
        "misses the blocker.",

        "=== BLOCKER 1 (reproduced by TWO parties: the adversarial auditor AND the "
        "orchestrator itself, against pristine HEAD, no mutation) === posting two legs whose "
        "direction is the enum's own .value string instead of the member -- Posting('Cash', "
        "'debit', Money(10_000)) and Posting(\"Owner's Equity\", 'credit', Money(10_000)) -- "
        "RETURNS a JournalEntry instead of raising. Result: Cash -100.00 USD, Owner's Equity "
        "-100.00 USD, total_debits 0.00, total_credits 200.00, is_balanced False, signed row "
        "sum -20000 where AC3 requires exactly 0. Uses ONLY Posting and Ledger.post(), both "
        "exported on __all__ -- this is NOT the accepted residual risk RR-1/RR-2; nothing "
        "reaches through an underscore. No test in tests/ passes a non-enum direction.",

        "=== WARNING 2 (found INDEPENDENTLY by BOTH auditors -- strong corroboration) === "
        "Ledger.currency is a plain writable public attribute (ledger.py:135) while "
        "LedgerAccount.currency is a read-only property. Reassigning it decouples post()'s "
        "currency pass from the currency accounts were opened with, so Money.__add__ raises "
        "from INSIDE the apply loop, leaving partial state: one leg debited with a history "
        "row, the other untouched, is_balanced False. Falsifies architecture NFR-1's proof "
        "that the apply loop cannot raise.",

        "=== WARNING 3 === the AST import-boundary guard (tests/test_ledger.py:128, "
        "IF-4/NFR-4/I9) matches only ast.ImportFrom with module == 'account'. Four ordinary "
        "import forms bypass it undetected: absolute 'from ledger.account import Account', "
        "'import ledger.account as acct', 'from . import account', and "
        "importlib.import_module('ledger.account'). HEAD is clean, so this is regression "
        "risk rather than a live defect -- but the guard's whole purpose is to catch the day "
        "someone reintroduces Account.",

        "=== WARNING 4 === tests/test_ledger.py:360-364 docstring asserts that nothing "
        "reachable through the public surface can push the ledger out of balance behind "
        "post()'s back. BLOCKER-1 and WARNING-2 both do exactly that through the documented "
        "public surface. The overstatement made the hole look consciously accepted when its "
        "largest part was never considered.",

        "=== THEATER DETECTION: the suite is NOT theatrical === 15 mutants run in an "
        "out-of-repo sandbox; 13 KILLED, including the two subtle ones (apply-before-balance-"
        "check atomicity, and classification ordering). Only the two already-flagged evidence "
        "gaps survived. Every load-bearing assertion demonstrably dies when its mechanism is "
        "broken.",

        "=== GAP-1 CONFIRMED, production code CORRECT === deleting the ledger's entire "
        "currency pass still yields 44 passed, because the existing test puts EUR on BOTH "
        "legs so Money.__add__ raises on the first _apply for the wrong reason. Under the "
        "mutant a mixed-currency entry leaves Cash 100.00 USD with a history row and "
        "is_balanced False. Under unmutated code the same entry raises the ledger's own "
        "currency-mismatch ValueError with both balances 0.00 and is_balanced True.",

        "=== GAP-2 CONFIRMED, production code CORRECT === deleting the len(postings) < 2 "
        "guard still yields 44 passed, because the single-posting test is redundantly caught "
        "by the debits!=credits check. Under the mutant post('empty', []) RETURNS "
        "JournalEntry(memo='empty', postings=()). Under unmutated code it raises "
        "UnbalancedEntry.",

        "=== AC STATUS === AC1 FALSIFIED by BLOCKER-1 (an unbalanced entry is accepted). "
        "AC2 holds for the arithmetic path (atomicity mutants M3/M4 both KILLED) but "
        "WARNING-2 exposes a non-arithmetic partial-state path. AC3 FALSIFIED by BLOCKER-1 "
        "(signed row sum -20000). AC4 SATISFIED -- git diff --exit-code vs base 5c28f22 on "
        "money.py/account.py/test_money.py/test_account.py returns exit 0, byte-identical, "
        "and per-file blob SHAs match the base tree.",

        "=== NOTES (non-blocking, recorded) === N3: 'double-entry across accounts' is not "
        "enforced across ACCOUNTS -- an entry with both legs on the same account is accepted, "
        "since only '>= 2 postings' is checked, not '>= 2 distinct accounts'. N4: no account-"
        "name hygiene -- ' ', tab, '  Cash  ' and 'Cash' open as distinct accounts, and a name "
        "containing a newline corrupts TrialBalance.__str__ layout. N1: glossary drift -- "
        "CONTEXT.md defines Direction as carried by the operation (deposit/withdraw), but "
        "Ledger carries it as a field on a data object. N5: architecture doc error -- 'exactly "
        "one is non-zero per row' is false for a zero-balance account. N6: bool passes as "
        "cents (Money(True) -> 1 cent). N8: _fmt float display loses precision near 1e17 cents "
        "(display only; the balanced verdict is int-exact).",

        "=== TRANSPORT + ASSURANCE DISCLOSURE === Policy routes this terminal audit to CODEX "
        "for cross-model independence. The orchestrator INDEPENDENTLY verified Codex is "
        "unreachable in this session: no 'codex' binary on PATH, no codex MCP tool in the "
        "deferred-tool registry, and no codex MCP server configured. The sanctioned fallback "
        "ran. COMPENSATING CONTROL: because assurance was already reduced, TWO independent "
        "adversarial auditors were dispatched on different lenses (cold-state validation + "
        "AC/ADR conformance; and adversarial invariant/integration) instead of one. Neither "
        "authored the code, so author != auditor holds; cross-model independence does NOT. "
        "The engine dispatched subagent_type 'reviewer', which has no shell in this host and "
        "cannot run cold-state validation, so fresh general-purpose agents were used; the "
        "substitution is disclosed rather than silent. Note that a single-auditor run would "
        "have MISSED the blocker: auditor 1 returned pass-with-findings, auditor 2 returned "
        "fail. The blocker was then reproduced a third time by the orchestrator directly.",
    ],
}

path = pathlib.Path(__file__).resolve().parents[2] / ".build-pipeline" / "_pump" / "audit-reply.json"
path.write_text(json.dumps(reply, indent=2), encoding="utf-8")
print("wrote", path)
