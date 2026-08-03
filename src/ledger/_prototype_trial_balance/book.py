"""PROTOTYPE — throwaway. In-memory posting log + sample data.

This is NOT the real `Ledger`. It is the smallest thing that can be asked for a
trial balance, so that the three candidate return shapes in `shapes.py` have
something real to be computed from.

Sign convention: `Line.amount` is positive for a debit, negative for a credit.
"""

from __future__ import annotations

from dataclasses import dataclass

from ..money import Money

# Report order for a trial balance: assets, liabilities, equity, income,
# expenses. Deliberately DIFFERENT from the order the accounts are first
# touched by the sample entries below -- that difference is the whole point of
# the ordering question.
ACCOUNT_KINDS: dict[str, str] = {
    "Cash": "asset",
    "Inventory": "asset",
    "Equipment": "asset",
    "Accounts Payable": "liability",
    "Bank Loan": "liability",
    "Owner's Equity": "equity",
    "Sales": "income",
    "Rent Expense": "expense",
}

_KIND_ORDER = ["asset", "liability", "equity", "income", "expense"]


def report_sort_key(account: str) -> tuple[int, str]:
    kind = ACCOUNT_KINDS.get(account, "expense")
    return (_KIND_ORDER.index(kind), account)


@dataclass(frozen=True)
class Line:
    account: str
    amount: Money  # positive == debit, negative == credit


@dataclass(frozen=True)
class JournalEntry:
    memo: str
    lines: tuple[Line, ...]

    @property
    def is_balanced(self) -> bool:
        return sum(line.amount.cents for line in self.lines) == 0


class Book:
    """A posting log. Accounts come into existence by being posted to."""

    def __init__(self, currency: str = "USD") -> None:
        self.currency = currency
        self.entries: list[JournalEntry] = []

    def post(self, entry: JournalEntry) -> None:
        self.entries.append(entry)

    def accounts_in_posting_order(self) -> list[str]:
        """Accounts in the order they were first touched. This is what a plain
        dict return shape gives you for free -- and it is not report order."""
        seen: list[str] = []
        for entry in self.entries:
            for line in entry.lines:
                if line.account not in seen:
                    seen.append(line.account)
        return seen

    def signed_balances(self) -> dict[str, Money]:
        """account -> signed balance, in posting order. Positive == debit."""
        totals: dict[str, Money] = {}
        for account in self.accounts_in_posting_order():
            totals[account] = Money(0, self.currency)
        for entry in self.entries:
            for line in entry.lines:
                totals[line.account] = totals[line.account] + line.amount
        return totals


def _d(cents: int) -> Money:
    return Money(cents)


def _c(cents: int) -> Money:
    return Money(-cents)


# A small coffee business. Note the order accounts first appear:
#   Cash, Owner's Equity, Equipment, Sales, Rent Expense, Bank Loan,
#   Inventory, Accounts Payable
# ...which is nothing like the order a trial balance should print them in.
SAMPLE_ENTRIES: list[JournalEntry] = [
    JournalEntry(
        "Owner seeds the business",
        (Line("Cash", _d(500_000)), Line("Owner's Equity", _c(500_000))),
    ),
    JournalEntry(
        "Buy the espresso machine",
        (Line("Equipment", _d(180_000)), Line("Cash", _c(180_000))),
    ),
    JournalEntry(
        "Coffee sales, week 1",
        (Line("Cash", _d(42_350)), Line("Sales", _c(42_350))),
    ),
    JournalEntry(
        "Rent, March",
        (Line("Rent Expense", _d(120_000)), Line("Cash", _c(120_000))),
    ),
    JournalEntry(
        "Loan from the bank",
        (Line("Cash", _d(250_000)), Line("Bank Loan", _c(250_000))),
    ),
    JournalEntry(
        "Beans on 30-day terms",
        (Line("Inventory", _d(36_500)), Line("Accounts Payable", _c(36_500))),
    ),
]

# Pressed with [x]. A real ledger should make this impossible, but the shapes
# still differ in whether a caller holding the RESULT can even tell.
BROKEN_ENTRY = JournalEntry(
    "Fat-fingered deposit (debits != credits)",
    (Line("Cash", _d(10_000)), Line("Sales", _c(1_000))),
)
