import pytest

from ledger import Money


def test_add():
    assert (Money(100) + Money(50)).cents == 150


def test_sub():
    assert (Money(100) - Money(50)).cents == 50


def test_currency_mismatch_rejected():
    with pytest.raises(ValueError):
        Money(100, "USD") + Money(100, "EUR")


def test_str():
    assert str(Money(1234)) == "12.34 USD"
