"""Single-currency accounts -- a running balance plus the entries that made it.

Currency rules are not enforced here. They are delegated to Money, so mixing
currencies surfaces as a ValueError out of the arithmetic rather than as an
error raised by Account itself.
"""

from __future__ import annotations

from .money import Money


class InsufficientFunds(Exception):
    """Raised when a withdrawal asks for more than the balance holds.

    The account is left untouched when this is raised -- the balance is
    unchanged and no entry is written to the history.
    """


class Account:
    """A mutable balance in one currency, with an append-only record of changes.

    Opens at zero and moves only through deposit and withdraw. The owner is an
    opaque label: it is stored and never interpreted. Amounts are Money in the
    account's own currency, and a mismatch raises ValueError from Money.

    Amounts are not checked for sign, so a negative one inverts the operation it
    is handed to -- see the TODO in withdraw.
    """

    def __init__(self, owner, currency="USD"):
        self.owner = owner
        self.currency = currency
        self._balance = Money(0, currency)
        self._history = []

    @property
    def balance(self):
        """The balance as it stands now.

        Money is frozen, so the value handed back cannot be used to reach in and
        mutate the account.
        """
        return self._balance

    def deposit(self, amount):
        """Pay amount in, record the entry, and hand back the new balance.

        Nothing is rejected: a negative amount lowers the balance and is still
        recorded as a deposit.
        """
        self._balance = self._balance + amount
        self._history.append(("deposit", amount))
        return self._balance

    def withdraw(self, amount):
        """Take amount out, record the entry, and hand back the new balance.

        Raises InsufficientFunds if amount is larger than the balance, and in
        that case nothing is mutated. The sufficiency test compares raw cents
        before any currency check, so an amount small enough to pass it but in
        the wrong currency gets through here and fails afterwards in
        Money.__sub__ with a ValueError.
        """
        # TODO: reject non-positive amounts -- a negative withdraw is a deposit today
        if amount.cents > self._balance.cents:
            raise InsufficientFunds(f"{amount} > {self._balance}")
        self._balance = self._balance - amount
        self._history.append(("withdraw", amount))
        return self._balance

    def history(self):
        """The (kind, amount) entries recorded so far, oldest first.

        kind is either "deposit" or "withdraw". Only operations that went through
        appear -- a rejected withdrawal leaves no trace. Each call builds a fresh
        shallow copy, so callers can mutate the list without touching the account.
        """
        return list(self._history)
