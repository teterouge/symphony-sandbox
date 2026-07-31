import pytest

from ledger import Account, Money
from ledger.account import InsufficientFunds


def test_deposit():
    a = Account("red")
    a.deposit(Money(500))
    assert a.balance.cents == 500


def test_withdraw():
    a = Account("red")
    a.deposit(Money(500))
    a.withdraw(Money(200))
    assert a.balance.cents == 300


def test_overdraw_rejected():
    a = Account("red")
    with pytest.raises(InsufficientFunds):
        a.withdraw(Money(1))
