"""PROTOTYPE — throwaway, but this is the part worth keeping.

Three candidate return shapes for `Ledger.trial_balance()`, each built from the
same `Book`, plus the four caller tasks implemented against each shape.

Pure: no I/O, no printing, no terminal codes. The TUI imports this; nothing
flows the other direction. The `render_*` functions return strings, they do not
print them.
"""

from __future__ import annotations

import json
from dataclasses import dataclass

from ..money import Money
from .book import ACCOUNT_KINDS, Book, report_sort_key


def _fmt(cents: int) -> str:
    return f"{cents / 100:>12,.2f}"


# ---------------------------------------------------------------------------
# SHAPE 1 -- dict[str, Money]
# ---------------------------------------------------------------------------


def trial_balance_dict(book: Book) -> dict[str, Money]:
    """Account name -> signed balance. Positive is a debit balance."""
    return book.signed_balances()


# ---------------------------------------------------------------------------
# SHAPE 2 -- list[TrialBalanceRow]
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class TrialBalanceRow:
    account: str
    kind: str
    debit: Money
    credit: Money


def trial_balance_rows(book: Book) -> list[TrialBalanceRow]:
    """Ordered rows, debit and credit split into their own columns."""
    rows = []
    for account, balance in book.signed_balances().items():
        rows.append(
            TrialBalanceRow(
                account=account,
                kind=ACCOUNT_KINDS.get(account, "unclassified"),
                debit=Money(max(balance.cents, 0), balance.currency),
                credit=Money(max(-balance.cents, 0), balance.currency),
            )
        )
    rows.sort(key=lambda r: report_sort_key(r.account))
    return rows


# ---------------------------------------------------------------------------
# SHAPE 3 -- a TrialBalance object
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class TrialBalance:
    rows: tuple[TrialBalanceRow, ...]
    currency: str = "USD"

    @property
    def total_debits(self) -> Money:
        return Money(sum(r.debit.cents for r in self.rows), self.currency)

    @property
    def total_credits(self) -> Money:
        return Money(sum(r.credit.cents for r in self.rows), self.currency)

    @property
    def is_balanced(self) -> bool:
        return self.total_debits.cents == self.total_credits.cents

    def __getitem__(self, account: str) -> Money:
        for row in self.rows:
            if row.account == account:
                return Money(row.debit.cents - row.credit.cents, self.currency)
        raise KeyError(account)

    def to_dict(self) -> dict:
        return {
            "currency": self.currency,
            "balanced": self.is_balanced,
            "total_debits": self.total_debits.cents,
            "total_credits": self.total_credits.cents,
            "rows": [
                {
                    "account": r.account,
                    "kind": r.kind,
                    "debit": r.debit.cents,
                    "credit": r.credit.cents,
                }
                for r in self.rows
            ],
        }

    def __str__(self) -> str:
        width = max([len(r.account) for r in self.rows] + [len("TOTAL")])
        lines = [f"{'Account':<{width}}  {'Debit':>12}  {'Credit':>12}"]
        lines.append("-" * (width + 28))
        for r in self.rows:
            debit = _fmt(r.debit.cents) if r.debit.cents else " " * 12
            credit = _fmt(r.credit.cents) if r.credit.cents else " " * 12
            lines.append(f"{r.account:<{width}}  {debit}  {credit}")
        lines.append("-" * (width + 28))
        lines.append(
            f"{'TOTAL':<{width}}  {_fmt(self.total_debits.cents)}  "
            f"{_fmt(self.total_credits.cents)}"
        )
        if not self.is_balanced:
            delta = self.total_debits.cents - self.total_credits.cents
            lines.append(f"OUT OF BALANCE by {_fmt(delta).strip()} {self.currency}")
        return "\n".join(lines)


def trial_balance_object(book: Book) -> TrialBalance:
    return TrialBalance(rows=tuple(trial_balance_rows(book)), currency=book.currency)


# ===========================================================================
# THE ACTUAL COMPARISON
#
# Four things a caller will really want to do, written out against each shape.
# The return values above are not the interesting output -- THIS is. Read these
# twelve functions as "the code every future caller has to write".
# ===========================================================================


# --- task: report ----------------------------------------------------------


def report__dict(tb: dict[str, Money]) -> str:
    # Caller must re-derive the debit/credit columns from the sign, and must
    # know the report order itself -- dict order is posting order.
    width = max(len(a) for a in tb)
    lines = [f"{'Account':<{width}}  {'Debit':>12}  {'Credit':>12}"]
    total_d = total_c = 0
    for account in sorted(tb, key=report_sort_key):
        cents = tb[account].cents
        debit = _fmt(cents) if cents > 0 else " " * 12
        credit = _fmt(-cents) if cents < 0 else " " * 12
        total_d += max(cents, 0)
        total_c += max(-cents, 0)
        lines.append(f"{account:<{width}}  {debit}  {credit}")
    lines.append(f"{'TOTAL':<{width}}  {_fmt(total_d)}  {_fmt(total_c)}")
    return "\n".join(lines)


def report__rows(tb: list[TrialBalanceRow]) -> str:
    # Ordering and the columns come for free. Totals do not.
    width = max(len(r.account) for r in tb)
    lines = [f"{'Account':<{width}}  {'Debit':>12}  {'Credit':>12}"]
    for r in tb:
        debit = _fmt(r.debit.cents) if r.debit.cents else " " * 12
        credit = _fmt(r.credit.cents) if r.credit.cents else " " * 12
        lines.append(f"{r.account:<{width}}  {debit}  {credit}")
    total_d = sum(r.debit.cents for r in tb)
    total_c = sum(r.credit.cents for r in tb)
    lines.append(f"{'TOTAL':<{width}}  {_fmt(total_d)}  {_fmt(total_c)}")
    return "\n".join(lines)


def report__object(tb: TrialBalance) -> str:
    return str(tb)


# --- task: lookup one account ----------------------------------------------


def lookup__dict(tb: dict[str, Money], account: str) -> Money:
    return tb[account]


def lookup__rows(tb: list[TrialBalanceRow], account: str) -> Money:
    # O(n) scan, and the caller reassembles the signed balance by hand.
    for r in tb:
        if r.account == account:
            return Money(r.debit.cents - r.credit.cents, r.debit.currency)
    raise KeyError(account)


def lookup__object(tb: TrialBalance, account: str) -> Money:
    return tb[account]


# --- task: does it balance? ------------------------------------------------


def balanced__dict(tb: dict[str, Money]) -> bool:
    return sum(m.cents for m in tb.values()) == 0


def balanced__rows(tb: list[TrialBalanceRow]) -> bool:
    return sum(r.debit.cents for r in tb) == sum(r.credit.cents for r in tb)


def balanced__object(tb: TrialBalance) -> bool:
    return tb.is_balanced


# --- task: export (API response / CSV) -------------------------------------


def export__dict(tb: dict[str, Money]) -> str:
    # No account classification survives -- it was never in the shape. Any
    # consumer that groups assets vs liabilities has to refetch it elsewhere.
    return json.dumps({a: m.cents for a, m in tb.items()}, indent=2)


def export__rows(tb: list[TrialBalanceRow]) -> str:
    return json.dumps(
        [
            {"account": r.account, "kind": r.kind,
             "debit": r.debit.cents, "credit": r.credit.cents}
            for r in tb
        ],
        indent=2,
    )


def export__object(tb: TrialBalance) -> str:
    return json.dumps(tb.to_dict(), indent=2)


# --- wiring ----------------------------------------------------------------

SHAPES = {
    "1": {
        "name": "dict[str, Money]",
        "build": trial_balance_dict,
        "tasks": {
            "report": report__dict,
            "lookup": lookup__dict,
            "balanced": balanced__dict,
            "export": export__dict,
        },
    },
    "2": {
        "name": "list[TrialBalanceRow]",
        "build": trial_balance_rows,
        "tasks": {
            "report": report__rows,
            "lookup": lookup__rows,
            "balanced": balanced__rows,
            "export": export__rows,
        },
    },
    "3": {
        "name": "TrialBalance object",
        "build": trial_balance_object,
        "tasks": {
            "report": report__object,
            "lookup": lookup__object,
            "balanced": balanced__object,
            "export": export__object,
        },
    },
}
