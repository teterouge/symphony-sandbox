from __future__ import annotations

from typing import Literal

from .money import Money

PostingKind = Literal["deposit", "withdraw"]
"""Which operation produced a history entry.

A closed set rather than a bare ``str``: per ``docs/decisions/0001-non-positive-amounts.md``
direction is carried by the operation and never by the sign of the amount, so the
operation name is the only thing that says which way the money moved. Spelling it as a
``Literal`` lets a type checker reject a third, unhandled kind at the point it is
appended rather than at the point a reader tries to interpret it.
"""

HistoryEntry = tuple[PostingKind, Money]
"""One row of an account's audit trail: the operation, and the magnitude it moved."""


class InsufficientFunds(Exception):
    pass


class InvalidAmount(ValueError):
    """A posting was attempted with an amount that is not strictly positive.

    Subclasses :class:`ValueError` so that callers which only care that the input
    was bad can catch the builtin, while callers that want to distinguish this
    case from any other ``ValueError`` can catch it by name.

    See ``docs/decisions/0001-non-positive-amounts.md``.
    """


def _require_positive(amount: Money, operation: str) -> None:
    """Reject any amount that is not strictly positive.

    Postings carry direction in the operation (``deposit`` / ``withdraw``) and
    magnitude in the amount. A non-positive amount would let the two disagree, so
    it is refused at the posting boundary before any state changes.

    Raises:
        InvalidAmount: if ``amount`` is zero or negative.
    """
    if amount.cents <= 0:
        raise InvalidAmount(
            f"{operation} requires a positive amount, got {amount}"
        )


class Account:
    def __init__(self, owner: str, currency: str = "USD") -> None:
        self.owner: str = owner
        self.currency: str = currency
        self._balance: Money = Money(0, currency)
        self._history: list[HistoryEntry] = []

    @property
    def balance(self) -> Money:
        return self._balance

    def deposit(self, amount: Money) -> Money:
        """Credit the account by a strictly positive amount.

        Raises:
            InvalidAmount: if ``amount`` is zero or negative. Nothing is recorded
                and the balance is left untouched.
        """
        _require_positive(amount, "deposit")
        self._balance = self._balance + amount
        self._history.append(("deposit", amount))
        return self._balance

    def withdraw(self, amount: Money) -> Money:
        """Debit the account by a strictly positive amount.

        The amount is validated before the funds check, so a negative amount is
        reported as what it is rather than slipping past ``InsufficientFunds`` --
        ``amount.cents > balance.cents`` is false for every negative.

        Raises:
            InvalidAmount: if ``amount`` is zero or negative.
            InsufficientFunds: if ``amount`` exceeds the current balance.

        In either case nothing is recorded and the balance is left untouched.
        """
        _require_positive(amount, "withdraw")
        if amount.cents > self._balance.cents:
            raise InsufficientFunds(f"{amount} > {self._balance}")
        self._balance = self._balance - amount
        self._history.append(("withdraw", amount))
        return self._balance

    def history(self) -> list[HistoryEntry]:
        """Return a copy of the audit trail, oldest posting first.

        The list is a copy, so mutating it does not disturb the account; the
        ``Money`` amounts inside it are frozen and need no copying.
        """
        return list(self._history)
