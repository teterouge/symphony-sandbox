"""Orchestrator-side independent verification of the cycle-3 class-level fix.

Mutates ONE guard at a time in an out-of-repo sandbox and re-runs the suite.
A guard whose deletion leaves the suite green is theater.
"""
import pathlib
import shutil
import subprocess
import sys
import tempfile
from types import SimpleNamespace
from unittest.mock import Mock

sys.path.insert(0, "src")
from ledger.ledger import Ledger, Posting, Direction, AccountKind  # noqa: E402
from ledger.money import Money  # noqa: E402


def fresh():
    b = Ledger()
    b.open_account("Cash", AccountKind.ASSET)
    b.open_account("Bank Loan", AccountKind.LIABILITY)
    b.open_account("Owner's Equity", AccountKind.EQUITY)
    return b


def snap(b):
    return {a.name: (a.balance.cents, len(a.history())) for a in b.accounts()}


def check(label, postings):
    b = fresh()
    before = snap(b)
    try:
        b.post(label, postings)
        outcome = "RETURNED (no raise)"
    except Exception as exc:
        outcome = f"{type(exc).__name__}: {exc}"
    after = snap(b)
    tb = b.trial_balance()
    total = sum(r.debit.cents - r.credit.cents for r in tb.rows)
    ok = (before == after) and tb.is_balanced and total == 0
    print(f"  [{'OK ' if ok else 'BAD'}] {label}")
    print(f"        -> {outcome}")
    print(f"        state unchanged={before == after} is_balanced={tb.is_balanced} signed_sum={total}")
    return ok


print("=" * 72)
print("A. Live behaviour: invalid leg is NEVER first, other legs balance")
print("=" * 72)
results = [
    check("duck-typed amount, float cents (BLOCKER 2)", [
        Posting("Cash", Direction.DEBIT, Money(100)),
        Posting("Bank Loan", Direction.DEBIT, SimpleNamespace(cents=0.5, currency="USD")),
        Posting("Owner's Equity", Direction.CREDIT, SimpleNamespace(cents=100.5, currency="USD")),
    ]),
    check("Mock(spec=Direction) lies about __class__ (WARNING 2)", [
        Posting("Cash", Direction.DEBIT, Money(10_000)),
        Posting("Bank Loan", Mock(spec=Direction), Money(555)),
        Posting("Owner's Equity", Direction.CREDIT, Money(10_000)),
    ]),
    check("string direction in a LATER leg (cycle-1 blocker)", [
        Posting("Cash", Direction.DEBIT, Money(10_000)),
        Posting("Bank Loan", "credit", Money(555)),
        Posting("Owner's Equity", Direction.CREDIT, Money(10_000)),
    ]),
    check("bare int amount in a LATER leg", [
        Posting("Cash", Direction.DEBIT, Money(10_000)),
        Posting("Bank Loan", Direction.DEBIT, 555),
        Posting("Owner's Equity", Direction.CREDIT, Money(10_555)),
    ]),
]
print(f"\n  all rejected cleanly, no partial state: {all(results)}")

print()
print("=" * 72)
print("B. Anti-theater: delete ONE guard at a time, suite must go RED")
print("=" * 72)
src = pathlib.Path("src/ledger/ledger.py").read_text(encoding="utf-8")
guards = {
    "post() direction guard": ("if posting.direction is not Direction.DEBIT", "raise TypeError"),
    "post() amount isinstance guard": ("if not isinstance(posting.amount, Money)", "raise TypeError"),
}
for name, (start_marker, _) in guards.items():
    i = src.find(start_marker)
    if i == -1:
        print(f"  [??] {name}: marker not found -- inspect manually")
        continue
    line_start = src.rfind("\n", 0, i) + 1
    end = src.find("\n\n", i)
    mutant = src[:line_start] + src[end + 1:]
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="sei9-c3-"))
    shutil.copytree("src", tmp / "src")
    shutil.copytree("tests", tmp / "tests")
    (tmp / "src" / "ledger" / "ledger.py").write_text(mutant, encoding="utf-8")
    r = subprocess.run([sys.executable, "-m", "pytest", "-q"],
                       cwd=tmp, capture_output=True, text=True)
    tail = [ln for ln in r.stdout.strip().splitlines() if ln.strip()][-1:]
    verdict = "KILLED (real)" if r.returncode != 0 else "SURVIVED -- THEATER"
    print(f"  [{verdict}] delete {name}: {tail}")
    shutil.rmtree(tmp, ignore_errors=True)
