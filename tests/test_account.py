import pytest

from ledger import Account, Money
from ledger.account import InsufficientFunds, InvalidAmount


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
