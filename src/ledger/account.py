from __future__ import annotations

from .money import Money


class InsufficientFunds(Exception):
    pass


class Account:
    def __init__(self, owner, currency="USD"):
        self.owner = owner
        self.currency = currency
        self._balance = Money(0, currency)
        self._history = []

    @property
    def balance(self):
        return self._balance

    def deposit(self, amount):
        self._balance = self._balance + amount
        self._history.append(("deposit", amount))
        return self._balance

    def withdraw(self, amount):
        # TODO: reject non-positive amounts -- a negative withdraw is a deposit today
        if amount.cents > self._balance.cents:
            raise InsufficientFunds(f"{amount} > {self._balance}")
        self._balance = self._balance - amount
        self._history.append(("withdraw", amount))
        return self._balance

    def history(self):
        return list(self._history)
