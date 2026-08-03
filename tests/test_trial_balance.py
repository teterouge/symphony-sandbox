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
