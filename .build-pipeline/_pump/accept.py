"""Record the human's answer to the BUILD_AUDIT PING through the engine's own writers.

The FSM halted at BUILD_AUDIT with `escalate` because the dispatch was terminal
(`terminal=True`), and a terminal gate is clean-gated:

    terminal_clean = terminal and policy.terminal_clean_gated()      # -> True
    passed = audit_clean if terminal_clean else audit_passed         # -> audit_clean
    audit_clean(a) := a.blockers == 0 and a.warnings == 0            # 0b/1w -> False

So 0b/1w can NEVER produce a structured pass at this gate, and cycle 6 > cap 5
=> ESCALATE. The human answered Q1(a): accept now at 0 blockers, file the residual
warning as follow-on work.

There is NO engine API for injecting a human PING answer -- `acceptable_deferrals`
(`['warnings->receipts']`) is declarative policy data with ZERO code references in
scripts/. So the acceptance is recorded here as durable artifacts via the engine's
own writers (receipts.write_receipt, checkpoint.CheckpointStore.write,
remote_status.write_status) rather than by faking a clean audit reply into the pump
cache. The terminal clean gate was OVERRIDDEN BY A HUMAN, not satisfied -- and this
record says so in those words.
"""
import os
import sys
from pathlib import Path

os.environ.setdefault("PYTHONUTF8", "1")
for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass

SKILL = Path(os.path.expanduser("~/.claude/skills/build-pipeline-orchestrator/scripts"))
sys.path.insert(0, str(SKILL))
TARGET = Path(__file__).resolve().parents[2]

import policy_loader as pl      # noqa: E402
import receipts as rc           # noqa: E402
import checkpoint as ck         # noqa: E402
import remote_status as rs      # noqa: E402

policy = pl.Policy.resolve(target_dir=TARGET)
phash = policy.hash()
print(f"policy {phash}")

DECISION = "docs/questions/SEI-9.md"

# --- 1. Acceptance receipt: the Q1(a) decision ------------------------------
r1 = rc.make_receipt(
    "SEI-9 is ACCEPTED at the terminal BUILD_AUDIT gate with 0 blockers and 1 residual "
    "warning. The gate was NOT satisfied -- audit_clean requires warnings==0 -- it was "
    "overridden on human authority answering the engine's own PING.",
    evidence=(
        "Engine halt: BUILD_AUDIT/escalate 'PING: 0b/1w after 5 cycles'. "
        "Cycle-6 terminal audit (_pump/cache/020-codex_build_audit.json): verdict "
        "pass-with-findings, 0 blockers, 1 warning. Trajectory 1b->1b->0b/5w->0b/3w->"
        "0b/3w->0b/1w, strictly converging, no repeated-blocker thrash. Cold-state "
        "61 passed exit 0; AC1-AC4 verified; AC4 byte-identical to base 5c28f22 "
        "(git diff --exit-code -> 0); 14/14 harness mutants killed, zero survivors. "
        f"Human decision recorded in {DECISION} Q1, answer (a)."
    ),
    confidence=0.9,
    reversibility="high",
    downstream_impact="low",
    policy_reason=(
        "policy definition_of_enough.BUILD_AUDIT.acceptable_deferrals = "
        "['warnings->receipts'] sanctions deferring a warning to a receipt. NOTE: that "
        "field is declarative -- it has zero code references in scripts/, so the engine "
        "does NOT mechanise it. This receipt IS the deferral, recorded by hand."
    ),
    state="BUILD_AUDIT",
    scope={"phase": "ledger-core", "subphase": "p1.s1", "ticket": "SEI-9"},
    rid="sei9-accept-terminal-gate",
)

# --- 2. The deferred warning itself, so it is not lost ----------------------
r2 = rc.make_receipt(
    "Residual WARNING-1 deferred to follow-on work: Ledger.post() type-enforces every "
    "FIELD of Posting but never that each element IS a Posting, so a stateful fake whose "
    "attribute reads change between calls clears all eight validation passes and then "
    "breaks the apply loop, leaving partial state. The CODE is defensible; the documented "
    "CLAIM ('the apply loop cannot raise for any input', spec I3 'provably non-raising "
    "apply loop', and the '# pragma: no cover - unreachable' marker) is FALSE.",
    evidence=(
        "Three executed reproductions in the cycle-6 audit, each leaving the ledger "
        "permanently unbalanced; one raises from the branch marked unreachable. "
        "Reachability is adversarial-only: real Posting is a frozen dataclass, so no "
        "plausible caller hits it. Human answered Q2 option (a) -- narrow the claim, "
        "docstring/pragma only, no behaviour change -- and Q1(a) explicitly scoped that "
        "fix to a follow-on ticket rather than a pre-merge blocker."
    ),
    confidence=0.9,
    reversibility="high",
    downstream_impact="low",
    policy_reason="warnings->receipts deferral, per the Q1(a) human decision.",
    state="BUILD_AUDIT",
    scope={"phase": "ledger-core", "subphase": "p1.s1", "finding": "WARNING-1"},
    rid="sei9-warning1-deferred",
)

# --- 3. Q3: an auditor directive overrode a locked spec exclusion -----------
r3 = rc.make_receipt(
    "InvalidAmount remains exported from ledger/__init__.py even though locked spec "
    "§7 item 14 lists re-exporting it as OUT OF SCOPE. A cycle-2 auditor directive thus "
    "overrode a locked artifact. Kept, under authority delegated by the human, who left "
    "Q3 open with 'take your recommendation and record it'.",
    evidence=(
        "Ledger.post() documents that it raises InvalidAmount, but the package did not "
        "export it, so a consumer of the declared public surface could not catch an "
        "exception the public method documents -- while UnbalancedEntry, UnknownAccount "
        "and DuplicateAccount all were exported. The export is additive and non-breaking. "
        "InsufficientFunds stays unexported: it is Account's, and Account is AC4-frozen. "
        f"{DECISION} Q3 left deliberately unanswered with explicit delegation."
    ),
    confidence=0.75,
    reversibility="high",
    downstream_impact="low",
    policy_reason=(
        "Ordinary implementation ambiguity delegated explicitly by the human. The "
        "GOVERNANCE precedent -- that an auditor directive silently outranked a locked "
        "artifact -- is recorded here as the durable flag rather than left implicit."
    ),
    state="BUILD_AUDIT",
    scope={"phase": "ledger-core", "subphase": "p1.s1", "spec_ref": "§7.14"},
    rid="sei9-invalidamount-export-override",
)

for r in (r1, r2, r3):
    errs = rc.validate_receipt(r)
    if errs:
        raise SystemExit(f"receipt invalid, refusing to write: {errs}")
    print("receipt ->", rc.write_receipt(TARGET, r))

# --- 4. Durable checkpoint for the acceptance ------------------------------
store = ck.CheckpointStore(TARGET)
rec = ck.make_record(
    "BUILD_AUDIT", "halted", phash,
    scope={"phase": "ledger-core", "subphase": "p1.s1", "ticket": "SEI-9"},
    phases=["ledger-core"],
    inputs=["spec::p1.s1", "plan::p1.s1", "arch::p1"],
    outputs=["src/ledger/ledger.py", "src/ledger/trial_balance.py",
             "src/ledger/__init__.py", "tests/test_ledger.py",
             "tests/test_trial_balance.py"],
    model_used="human",
    commands_run=["pytest -q -> 61 passed",
                  "git diff --exit-code 5c28f22 HEAD -- src/ledger/account.py "
                  "src/ledger/money.py tests/test_account.py tests/test_money.py -> exit 0"],
    validation_tier_reached="tier_5",
    audit_status={"build::p1.s1": {"cycles": 6, "blockers": 0, "warnings": 1,
                                   "verdict": "pass-with-findings",
                                   "terminal_clean_gate": "NOT satisfied -- human override",
                                   "codex": "unreachable; fallback auditors, reduced assurance"},
                  },
    assumptions=[r1["id"], r2["id"], r3["id"]],
    risks=["FSM did not traverse AUDITOR_DIRECTED_TRANSCRIPTION, DOCUMENT or COMPLETE: "
           "the run terminated at BUILD_AUDIT by human acceptance, not by a structured pass.",
           "Cross-model independence absent (Codex unreachable all 6 cycles); assurance "
           "reduced, compensated by 8 independent fallback auditors."],
    lineage_refs=["0020-BUILD_AUDIT.json"],
    resume_hint=("HUMAN ACCEPTED at 0b/1w per docs/questions/SEI-9.md Q1(a). Terminal "
                 "clean gate overridden, not satisfied. Residual WARNING-1 deferred to a "
                 "follow-on ticket (Q2 answer (a): narrow the claim, docstrings + pragma "
                 "only). Do NOT resume more BUILD_AUDIT cycles for SEI-9."),
)
errs = ck.validate_record({**rec, "ordinal": 0})
if errs:
    raise SystemExit(f"checkpoint invalid, refusing to write: {errs}")
print("checkpoint ->", store.write(rec))

# --- 5. Status: no longer awaiting a human --------------------------------
st = rs.build_status(
    current_state="BUILD_AUDIT",
    last_completed_state="BUILD_AUDIT",
    active_policy=f"{policy.family} (codex=final-gate-only)",
    glyph="done",
    scope="SEI-9 :: phase ledger-core / subphase p1.s1",
    work_completed=[
        "BUILD executed against the locked plan",
        "BUILD_AUDIT x6 with independent adversarial auditors",
        "AC1-AC4 verified; 61 tests pass; 14/14 mutants killed",
        "Human accepted at 0 blockers / 1 warning (Q1(a)); warning deferred to receipt",
    ],
    current_blockers=[],
    human_decisions_required=[],
    risks=["Run terminated at BUILD_AUDIT by human acceptance; the FSM did NOT reach "
           "COMPLETE, and DOCUMENT / AUDITOR_DIRECTED_TRANSCRIPTION never ran.",
           "Codex unreachable throughout: no cross-model independence."],
    validation_status={"pytest": "61 passed", "cold_state": "exit 0",
                       "ac4_frozen_diff": "exit 0", "mutation": "14/14 killed"},
    audit_status={"build::p1.s1": "pass-with-findings 0b/1w (accepted by human)"},
    next_action="human merges PR #4; residual WARNING-1 filed as follow-on work",
    confidence=0.9,
    assumptions=[r1["id"], r2["id"], r3["id"]],
)
errs = rs.validate_status(st)
if errs:
    raise SystemExit(f"status invalid, refusing to write: {errs}")
print("status ->", rs.write_status(TARGET, st))
print("OK")
