import typing

import pytest

from ledger import Account, Money
from ledger.account import HistoryEntry, InsufficientFunds, InvalidAmount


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


# --- Non-positive amounts (docs/decisions/0001-non-positive-amounts.md) -------
#
# The rule: deposit and withdraw both require a strictly positive amount.
# Direction lives in the operation, magnitude in the number, and a rejected
# posting leaves the account exactly as it was.


@pytest.mark.parametrize("cents", [-500, -1, 0])
@pytest.mark.parametrize("operation", ["deposit", "withdraw"])
def test_non_positive_amount_rejected(operation, cents):
    """Both boundaries, both methods: 0 and anything below it are refused."""
    a = Account("red")
    a.deposit(Money(1000))

    with pytest.raises(InvalidAmount):
        getattr(a, operation)(Money(cents))


@pytest.mark.parametrize("cents", [-500, 0])
@pytest.mark.parametrize("operation", ["deposit", "withdraw"])
def test_rejected_posting_leaves_account_untouched(operation, cents):
    """A refused posting changes neither the balance nor the audit trail."""
    a = Account("red")
    a.deposit(Money(1000))
    history_before = a.history()

    with pytest.raises(InvalidAmount):
        getattr(a, operation)(Money(cents))

    assert a.balance.cents == 1000
    assert a.history() == history_before


@pytest.mark.parametrize("operation", ["deposit", "withdraw"])
def test_one_cent_is_accepted(operation):
    """The smallest positive amount is on the legal side of the boundary."""
    a = Account("red")
    a.deposit(Money(1000))

    getattr(a, operation)(Money(1))

    assert a.balance.cents == (1001 if operation == "deposit" else 999)


def test_negative_withdraw_does_not_bypass_the_funds_check():
    """Regression: `amount.cents > balance.cents` is false for every negative,
    so a negative withdraw used to slip past InsufficientFunds and *credit* an
    empty account. It must now be refused as a bad amount, not as overdraft."""
    a = Account("red")

    with pytest.raises(InvalidAmount):
        a.withdraw(Money(-500))

    assert a.balance.cents == 0
    assert a.history() == []


def test_invalid_amount_is_a_value_error():
    """Callers that only care 'the input was bad' can catch the builtin."""
    a = Account("red")

    with pytest.raises(ValueError):
        a.deposit(Money(0))


def test_money_may_still_hold_negatives():
    """The rule lives at the posting boundary, not in Money -- subtraction has
    to be able to produce a negative difference to be useful at all."""
    assert Money(100).cents == 100
    assert (Money(100) - Money(500)).cents == -400


# --- Type hints (SEI-6) ------------------------------------------------------
#
# `account.py` uses `from __future__ import annotations`, so every hint is stored
# as a *string* and is never evaluated at import time. A typo or an undefined
# name therefore imports and runs perfectly happily and only fails when someone
# -- a type checker, a docs tool, or a caller using typing.get_type_hints --
# tries to resolve it. These tests force that resolution.


def _hints(member):
    """Resolved type hints for a method, or for a property's getter."""
    return typing.get_type_hints(getattr(member, "fget", member))


def test_every_annotated_member_resolves():
    """Every hint on the public surface names something that actually exists."""
    for name in ["__init__", "deposit", "withdraw", "history", "balance"]:
        _hints(getattr(Account, name))


def test_init_is_fully_annotated():
    hints = _hints(Account.__init__)
    assert hints == {"owner": str, "currency": str, "return": type(None)}


def test_balance_and_postings_return_money():
    assert _hints(Account.balance)["return"] is Money
    for name in ["deposit", "withdraw"]:
        hints = _hints(getattr(Account, name))
        assert hints["amount"] is Money
        assert hints["return"] is Money


def test_history_return_is_precise_not_a_bare_list():
    """The AC: `history()` returns a precise type, not bare `list`."""
    returns = _hints(Account.history)["return"]

    assert returns is not list, "bare `list` says nothing about what is in it"
    assert returns == list[HistoryEntry]
    assert typing.get_args(returns), "the element type must be spelled out"


def test_history_entry_matches_what_history_actually_contains():
    """The annotation is only worth anything if it describes the real values."""
    kind_hint, money_hint = typing.get_args(HistoryEntry)

    a = Account("red")
    a.deposit(Money(500))
    a.withdraw(Money(200))

    kinds = [kind for kind, _ in a.history()]
    assert kinds == ["deposit", "withdraw"]
    # Both observed kinds are members of the declared Literal, and the Literal
    # claims nothing the account cannot actually produce.
    assert set(kinds) == set(typing.get_args(kind_hint))
    assert all(isinstance(amount, money_hint) for _, amount in a.history())
