"""Orchestrator-side independent verification of the two cycle-2 findings."""
import subprocess
import sys
from types import SimpleNamespace

sys.path.insert(0, "src")
from ledger.ledger import Ledger, Posting, Direction, AccountKind  # noqa: E402
from ledger.money import Money  # noqa: E402


def fresh():
    b = Ledger()
    b.open_account("Cash", AccountKind.ASSET)
    b.open_account("Bank Loan", AccountKind.LIABILITY)
    b.open_account("Owner's Equity", AccountKind.EQUITY)
    return b


def state(b):
    return {a.name: (a.balance.cents, len(a.history())) for a in b.accounts()}


print("=" * 70)
print("FINDING A: Posting.amount type is unenforced (same class as direction)")
print("=" * 70)
b = fresh()
before = state(b)
try:
    e = b.post("duck-typed amount with float cents", [
        Posting("Cash", Direction.DEBIT, Money(100)),
        Posting("Bank Loan", Direction.DEBIT, SimpleNamespace(cents=0.5, currency="USD")),
        Posting("Owner's Equity", Direction.CREDIT, SimpleNamespace(cents=100.5, currency="USD")),
    ])
    print("post() RETURNED:", type(e).__name__)
except Exception as exc:
    print(f"RAISED {type(exc).__name__}: {exc}")
after = state(b)
tb = b.trial_balance()
print("  before        :", before)
print("  after         :", after)
print("  STATE UNCHANGED:", before == after)
print("  is_balanced   :", tb.is_balanced)
print("  signed row sum:", sum(r.debit.cents - r.credit.cents for r in tb.rows), "(AC3 requires 0)")

print()
print("FINDING A2: bare int amount (plausible caller slip)")
b = fresh()
before = state(b)
try:
    b.post("bare int", [
        Posting("Cash", Direction.DEBIT, 10_000),
        Posting("Owner's Equity", Direction.CREDIT, Money(10_000)),
    ])
    print("  post() RETURNED (no raise)")
except Exception as exc:
    print(f"  RAISED {type(exc).__name__}: {exc}")
print("  STATE UNCHANGED:", before == state(b), "(documented Raises: has no AttributeError)")

print()
print("=" * 70)
print("FINDING B: is the BLOCKER-1 regression test theater?")
print("  (delete ONLY post()'s direction guard, keep hardened _apply, re-run)")
print("=" * 70)
src = open("src/ledger/ledger.py", encoding="utf-8").read()
needle = "            if not isinstance(posting.direction, Direction):"
i = src.find(needle)
if i == -1:
    print("  !! guard block not found -- inspect manually")
else:
    end = src.find("\n\n", src.find("posting.direction!r}", i))
    mutant = src[:i] + src[end:]
    print("  removed", len(src) - len(mutant), "chars from post()'s direction guard")
    import pathlib
    import shutil
    import tempfile
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="sei9-orch-"))
    shutil.copytree("src", tmp / "src")
    shutil.copytree("tests", tmp / "tests")
    (tmp / "src" / "ledger" / "ledger.py").write_text(mutant, encoding="utf-8")
    r = subprocess.run(
        [sys.executable, "-m", "pytest", "-q"],
        cwd=tmp, capture_output=True, text=True,
    )
    tail = [ln for ln in r.stdout.strip().splitlines() if ln.strip()][-1:]
    print("  MUTANT SUITE RESULT:", tail, "exit", r.returncode)
    print("  -> SURVIVED (test is theater)" if r.returncode == 0 else "  -> KILLED (test is real)")
    print("  sandbox:", tmp)
