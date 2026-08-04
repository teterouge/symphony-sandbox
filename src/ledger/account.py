"""Single-account balances backed by an append-only posting history.

An account fixes one currency at construction and tracks a running balance in
:class:`~ledger.money.Money`, so every figure stays in integer minor units.

Postings are all-or-nothing: a rejected deposit or withdrawal leaves both the
balance and the history exactly as they were. Anything the history records
actually happened.
"""

from __future__ import annotations

from .money import Money


class InsufficientFunds(Exception):
    """A withdrawal was refused because the account does not hold enough.

    Only ever raised after the amount has already passed validation, so it means
    the balance was too small -- never that the amount itself was nonsense. That
    case is :class:`InvalidAmount`.

    Deliberately not a :class:`ValueError`: the caller's input was well formed,
    the account was simply short.
    """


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
    """One owner's balance in a single currency, plus how it got there.

    The balance starts at zero and moves only through :meth:`deposit` and
    :meth:`withdraw`; ``owner`` is stored as given and never interpreted.

    The currency is fixed at construction, but ``Account`` does not police it.
    Mismatches are caught downstream by ``Money`` arithmetic, which raises
    ``ValueError`` -- so a wrong-currency posting is always refused, just not
    always by this class.

    That split has one sharp edge worth knowing. :meth:`withdraw` screens for
    sufficient funds by comparing raw ``cents``, which is currency-blind. A
    wrong-currency amount whose integer ``cents`` exceeds the balance is
    therefore rejected as :class:`InsufficientFunds`, with a message comparing
    unlike currencies, before the mismatch is ever noticed. A smaller one gets
    past the screen and fails as ``ValueError`` instead. The posting is refused
    either way and no state changes -- only the exception type differs, so do
    not read :class:`InsufficientFunds` as proof the currencies matched.

    Instances are mutable and carry no synchronisation of their own.
    """

    def __init__(self, owner, currency="USD"):
        self.owner = owner
        self.currency = currency
        self._balance = Money(0, currency)
        self._history = []

    @property
    def balance(self):
        """The current balance, zero at construction.

        ``Money`` is frozen and postings rebind rather than mutate, so the value
        returned here is a stable snapshot: holding on to it across later
        postings will not silently change it.
        """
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

    def history(self):
        """Completed postings, oldest first.

        Each entry is an ``(operation, amount)`` pair, where ``operation`` is
        ``"deposit"`` or ``"withdraw"`` and ``amount`` is the ``Money`` exactly as
        it was supplied. Amounts are unsigned -- direction lives in
        ``operation``, so summing them without reading it is meaningless.

        Only postings that succeeded appear. A rejected one leaves no trace, so
        this is a record of what happened rather than what was attempted.

        A new list is returned on every call and callers may mutate it freely;
        the ``Money`` entries inside are shared, but frozen.
        """
        return list(self._history)
