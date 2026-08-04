"""Orchestrator-side independent verification of the cycle-4 root-cause fix."""
import sys
from dataclasses import dataclass
from types import SimpleNamespace
from unittest.mock import Mock

sys.path.insert(0, "src")
from ledger.ledger import Ledger, Posting, Direction, AccountKind  # noqa: E402
from ledger.money import Money  # noqa: E402


class RaisingRadd(Money):
    """A Money subclass that hijacks reflected addition (Money defines no __radd__)."""
    def __radd__(self, other):
        raise RuntimeError("__radd__ hijack")


@dataclass(frozen=True)
class NoValidation(Money):
    """A Money subclass that skips Money's 'cents must be an int' invariant."""
    def __post_init__(self):
        pass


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
        msg = str(exc)
        outcome = f"{type(exc).__name__}: {msg[:70]}"
    after = snap(b)
    tb = b.trial_balance()
    total = sum(r.debit.cents - r.credit.cents for r in tb.rows)
    clean = (before == after) and tb.is_balanced and total == 0
    print(f"  [{'OK ' if clean else 'BAD'}] {label}")
    print(f"        {outcome}")
    if not clean:
        print(f"        !! before={before} after={after} balanced={tb.is_balanced} sum={total}")
    return clean


print("=" * 74)
print("W1: can ANY amount type still make the apply loop raise mid-entry?")
print("    (invalid leg is leg 2 of 3; legs 1+3 balance so totals cannot mask it)")
print("=" * 74)
r = [
    check("Money subclass hijacking __radd__", [
        Posting("Cash", Direction.DEBIT, Money(100)),
        Posting("Bank Loan", Direction.DEBIT, RaisingRadd(50)),
        Posting("Owner's Equity", Direction.CREDIT, Money(150)),
    ]),
    check("Money subclass skipping __post_init__, float cents", [
        Posting("Cash", Direction.DEBIT, Money(100)),
        Posting("Bank Loan", Direction.DEBIT, NoValidation(0.5)),
        Posting("Owner's Equity", Direction.CREDIT, NoValidation(100.5)),
    ]),
    check("plain duck-typed SimpleNamespace", [
        Posting("Cash", Direction.DEBIT, Money(100)),
        Posting("Bank Loan", Direction.DEBIT, SimpleNamespace(cents=50, currency="USD")),
        Posting("Owner's Equity", Direction.CREDIT, Money(150)),
    ]),
    check("Mock(spec=Direction) (defeats isinstance)", [
        Posting("Cash", Direction.DEBIT, Money(100)),
        Posting("Bank Loan", Mock(spec=Direction), Money(50)),
        Posting("Owner's Equity", Direction.CREDIT, Money(150)),
    ]),
]
print(f"\n  all rejected cleanly with no partial state: {all(r)}")

print()
print("=" * 74)
print("W2: open_account sibling enum")
print("=" * 74)
b = Ledger()
try:
    b.open_account("Cash", Mock(spec=AccountKind))
    print("  [BAD] Mock(spec=AccountKind) ACCEPTED")
    try:
        b.trial_balance()
    except Exception as e:
        print(f"        -> trial_balance() then raises bare {type(e).__name__}")
except TypeError as e:
    print(f"  [OK ] Mock(spec=AccountKind) rejected: TypeError: {str(e)[:60]}")
print(f"  sanity: real member still works -> "
      f"{b.open_account('Real', AccountKind.ASSET).kind.value!r}")

print()
print("=" * 74)
print("W4: is the balanced verdict integer-exact at 1e18 cents?")
print("=" * 74)
b2 = Ledger()
b2.open_account("A", AccountKind.ASSET)
b2.open_account("B", AccountKind.EQUITY)
big = 10**18
try:
    b2.post("off-by-one-cent at 1e18", [
        Posting("A", Direction.DEBIT, Money(big)),
        Posting("B", Direction.CREDIT, Money(big + 1)),
    ])
    print("  [BAD] a 1-cent imbalance at 1e18 was ACCEPTED")
except Exception as e:
    print(f"  [OK ] rejected: {type(e).__name__}: {str(e)[:70]}")
print(f"  float would have said equal: {float(big) == float(big + 1)}")
