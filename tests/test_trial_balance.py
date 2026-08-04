import pytest

from ledger import (
    AccountKind,
    Direction,
    Ledger,
    Money,
    Posting,
    TrialBalance,
    TrialBalanceRow,
)


def test_trial_balance_returns_object_with_required_surface():
    """PO-5: ADR 0002's return shape -- `Ledger.trial_balance()` returns a
    `TrialBalance` with all six required surface members, each behaving."""
    book = Ledger()
    book.open_account("Cash", AccountKind.ASSET)
    book.open_account("Owner's Equity", AccountKind.EQUITY)
    book.post(
        "owner investment",
        [
            Posting("Cash", Direction.DEBIT, Money(10_000)),
            Posting("Owner's Equity", Direction.CREDIT, Money(10_000)),
        ],
    )

    tb = book.trial_balance()

    assert isinstance(tb, TrialBalance)
    assert tb.rows == (
        TrialBalanceRow("Cash", "asset", Money(10_000), Money(0)),
        TrialBalanceRow("Owner's Equity", "equity", Money(0), Money(10_000)),
    )
    assert tb.total_debits == Money(10_000)
    assert tb.total_credits == Money(10_000)
    assert tb.is_balanced is True
    assert tb["Cash"] == Money(10_000)
    assert tb["Owner's Equity"] == Money(-10_000)
    assert "Cash" in str(tb)


def test_str_announces_out_of_balance_unprompted():
    """PO-7: `__str__` states the out-of-balance condition without being
    asked, and stays silent about it when the book balances. `post()`
    cannot itself produce an out-of-balance `TrialBalance` (it refuses
    unbalanced entries), so both are constructed directly."""
    balanced = TrialBalance(
        rows=(
            TrialBalanceRow("Cash", "asset", Money(100), Money(0)),
            TrialBalanceRow("Owner's Equity", "equity", Money(0), Money(100)),
        ),
    )
    assert "OUT OF BALANCE" not in str(balanced)

    unbalanced = TrialBalance(
        rows=(
            TrialBalanceRow("Cash", "asset", Money(190), Money(0)),
            TrialBalanceRow("Owner's Equity", "equity", Money(0), Money(100)),
        ),
    )
    assert "OUT OF BALANCE by 0.90 USD" in str(unbalanced)


def test_to_dict_has_exact_shape():
    """MAJOR: `to_dict()` was carried over from the prototype but untested."""
    tb = TrialBalance(
        rows=(
            TrialBalanceRow("Cash", "asset", Money(100), Money(0)),
            TrialBalanceRow("Owner's Equity", "equity", Money(0), Money(100)),
        ),
    )

    assert tb.to_dict() == {
        "currency": "USD",
        "balanced": True,
        "total_debits": 100,
        "total_credits": 100,
        "rows": [
            {"account": "Cash", "kind": "asset", "debit": 100, "credit": 0},
            {"account": "Owner's Equity", "kind": "equity", "debit": 0, "credit": 100},
        ],
    }


def test_trial_balance_rows_is_a_tuple():
    """MINOR: `.rows` stays a tuple, matching ADR 0002's required surface."""
    book = Ledger()
    book.open_account("Cash", AccountKind.ASSET)
    assert isinstance(book.trial_balance().rows, tuple)


def test_str_renders_with_no_rows():
    """NIT: an empty trial balance renders without crashing."""
    tb = TrialBalance(rows=())
    rendered = str(tb)
    assert "TOTAL" in rendered
    assert "OUT OF BALANCE" not in rendered


def test_is_balanced_stays_exact_at_extreme_magnitude_never_via_float():
    """WARNING 4 (auditor-directed, cycle 4): `total_debits`, `total_credits`
    and `is_balanced` must sum and compare exact Python `int`s the whole way
    through -- never round-trip through a `float`. Repo rule: "Money is
    always integer minor units. Never floats." IEEE-754 doubles can no
    longer represent every integer exactly once magnitude passes 2**53
    (~9.007e15): verified in this interpreter that
    `float(10**18) == float(10**18 + 1)` is `True`, while
    `10**18 == 10**18 + 1` is `False`. So at `10**18` cents, a book that is
    genuinely off by exactly one cent is reported UNBALANCED under the
    integer path this module ships, and would be silently reported BALANCED
    if any intermediate sum or comparison went through `float`. This test
    would die under any of the three faults (`total_debits` going through
    `float`, `total_credits` going through `float`, or `is_balanced`
    comparing via `float`) -- the off-by-one cent is put on the debit side
    for one unbalanced book and the credit side for another, since
    `10**18` alone happens to round-trip through `float` exactly and so
    would not, on its own, catch a `total_credits`-only fault."""
    huge = 10**18

    balanced = TrialBalance(
        rows=(
            TrialBalanceRow("Cash", "asset", Money(huge), Money(0)),
            TrialBalanceRow("Owner's Equity", "equity", Money(0), Money(huge)),
        ),
    )
    assert balanced.total_debits == Money(huge)
    assert balanced.total_credits == Money(huge)
    assert balanced.is_balanced is True

    debit_side_off_by_one = TrialBalance(
        rows=(
            TrialBalanceRow("Cash", "asset", Money(huge + 1), Money(0)),
            TrialBalanceRow("Owner's Equity", "equity", Money(0), Money(huge)),
        ),
    )
    assert debit_side_off_by_one.total_debits == Money(huge + 1)
    assert debit_side_off_by_one.total_credits == Money(huge)
    assert debit_side_off_by_one.is_balanced is False

    credit_side_off_by_one = TrialBalance(
        rows=(
            TrialBalanceRow("Cash", "asset", Money(huge), Money(0)),
            TrialBalanceRow("Owner's Equity", "equity", Money(0), Money(huge + 1)),
        ),
    )
    assert credit_side_off_by_one.total_debits == Money(huge)
    assert credit_side_off_by_one.total_credits == Money(huge + 1)
    assert credit_side_off_by_one.is_balanced is False


def test_getitem_absent_account_raises_keyerror_not_prefix_match():
    """WARNING 5 (auditor-directed, cycle 4): spec R5 requires
    `TrialBalance.__getitem__` to raise `KeyError` for an account name that
    is not a row -- untested until now. Two faults would otherwise survive
    unnoticed: returning `None` (or any non-raising value) instead of
    raising, and matching by `str.startswith` instead of exact equality (so
    `tb["Cas"]`, a strict prefix of `"Cash"`, would wrongly return `Cash`'s
    row instead of raising). Both a wholly absent name and a partial/prefix
    name are checked here."""
    tb = TrialBalance(
        rows=(
            TrialBalanceRow("Cash", "asset", Money(700), Money(0)),
            TrialBalanceRow("Owner's Equity", "equity", Money(0), Money(700)),
        ),
    )

    with pytest.raises(KeyError):
        tb["Bank Loan"]

    with pytest.raises(KeyError):
        tb["Cas"]
