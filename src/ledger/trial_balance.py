"""The trial balance report shape.

Lifted from the prototype on ``research/trial-balance-shape`` per
``docs/decisions/0002-trial-balance-return-shape.md`` (ADR 0002, "Option 3").
Only ``TrialBalanceRow``, ``TrialBalance`` (including its ``to_dict`` export
method), the ``_fmt`` helper and the ``__str__`` renderer are carried over;
the prototype's dict/rows shapes, its
comparison functions, its ``Book`` dependency, its static ``ACCOUNT_KINDS``
map and ``report_sort_key`` are dropped -- ``Ledger`` (see ``ledger.py``)
now owns classification and ordering.

Pure and I/O-free by design, per ADR 0002: this module must not import
``ledger.py``, so the report type stays as liftable as the prototype's was.
"""

from __future__ import annotations

from dataclasses import dataclass

from .money import Money


def _fmt(cents: int) -> str:
    return f"{cents / 100:>12,.2f}"


@dataclass(frozen=True)
class TrialBalanceRow:
    account: str
    kind: str
    debit: Money
    credit: Money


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
        """The prototype's JSON-export shape, lifted as-is under ADR 0002's
        "lift `TrialBalance`/`TrialBalanceRow`" instruction. Not one of ADR
        0002's six required surface members."""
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
