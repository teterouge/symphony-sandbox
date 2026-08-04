import ast
import inspect

import pytest

import ledger.ledger as ledger_module
from ledger import (
    AccountKind,
    Direction,
    DuplicateAccount,
    Ledger,
    JournalEntry,
    Money,
    Posting,
    UnbalancedEntry,
    UnknownAccount,
)
from ledger.account import InvalidAmount


def _account(ledger: Ledger, name: str):
    return next(a for a in ledger.accounts() if a.name == name)


def test_post_balanced_entry_moves_both_balances():
    """PO-1: opening accounts and posting a balanced entry moves both
    balances by the posted amounts and records both histories."""
    book = Ledger()
    book.open_account("Cash", AccountKind.ASSET)
    book.open_account("Owner's Equity", AccountKind.EQUITY)

    entry = book.post(
        "owner investment",
        [
            Posting("Cash", Direction.DEBIT, Money(10_000)),
            Posting("Owner's Equity", Direction.CREDIT, Money(10_000)),
        ],
    )

    assert isinstance(entry, JournalEntry)
    assert entry.memo == "owner investment"

    cash = _account(book, "Cash")
    equity = _account(book, "Owner's Equity")

    assert cash.balance == Money(10_000)
    assert equity.balance == Money(-10_000)
    assert cash.history() == [(Direction.DEBIT, Money(10_000))]
    assert equity.history() == [(Direction.CREDIT, Money(10_000))]


def test_unbalanced_entry_leaves_no_partial_state():
    """PO-2: a rejected entry leaves every balance and every history
    byte-identical to before the call. The rejected entry's first posting
    (a debit to Cash) would, on its own, have been perfectly valid -- it is
    the entry as a whole that fails to balance -- so this test would catch
    a bug that applied postings one at a time instead of atomically."""
    book = Ledger()
    book.open_account("Cash", AccountKind.ASSET)
    book.open_account("Owner's Equity", AccountKind.EQUITY)
    book.open_account("Bank Loan", AccountKind.LIABILITY)

    book.post(
        "seed",
        [
            Posting("Cash", Direction.DEBIT, Money(5_000)),
            Posting("Owner's Equity", Direction.CREDIT, Money(5_000)),
        ],
    )

    accounts = {a.name: a for a in book.accounts()}
    balances_before = {name: acct.balance for name, acct in accounts.items()}
    histories_before = {name: acct.history() for name, acct in accounts.items()}

    with pytest.raises(UnbalancedEntry):
        book.post(
            "unbalanced",
            [
                Posting("Cash", Direction.DEBIT, Money(1_000)),
                Posting("Bank Loan", Direction.CREDIT, Money(500)),
            ],
        )

    balances_after = {name: acct.balance for name, acct in accounts.items()}
    histories_after = {name: acct.history() for name, acct in accounts.items()}

    assert balances_after == balances_before
    assert histories_after == histories_before


def test_trial_balance_sums_to_zero():
    """PO-3: per-account balances sum to zero, and the report agrees with
    itself on totals and balanced-ness."""
    book = Ledger()
    book.open_account("Cash", AccountKind.ASSET)
    book.open_account("Equipment", AccountKind.ASSET)
    book.open_account("Bank Loan", AccountKind.LIABILITY)
    book.open_account("Owner's Equity", AccountKind.EQUITY)

    book.post(
        "seed",
        [
            Posting("Cash", Direction.DEBIT, Money(10_000)),
            Posting("Owner's Equity", Direction.CREDIT, Money(10_000)),
        ],
    )
    book.post(
        "financed equipment",
        [
            Posting("Equipment", Direction.DEBIT, Money(3_000)),
            Posting("Bank Loan", Direction.CREDIT, Money(3_000)),
        ],
    )

    tb = book.trial_balance()

    assert sum(row.debit.cents - row.credit.cents for row in tb.rows) == 0
    assert tb.total_debits == tb.total_credits
    assert tb.is_balanced


def test_ledger_does_not_touch_account():
    """PO-4: `ledger.py` imports nothing from `account.py` except the shared
    `InvalidAmount` exception type -- never the `Account` class itself."""
    tree = ast.parse(inspect.getsource(ledger_module))
    imported_from_account: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and node.module == "account":
            imported_from_account.update(alias.name for alias in node.names)

    assert imported_from_account == {"InvalidAmount"}


def test_report_order_is_classification_not_posting_order():
    """PO-6: rows are ordered by classification (asset, liability, equity,
    income, expense), never by posting order. Accounts are opened and
    posted to in an order that deliberately differs from report order, so
    this test would fail if rows merely echoed dict/posting order."""
    book = Ledger()
    book.open_account("Bank Loan", AccountKind.LIABILITY)
    book.open_account("Sales", AccountKind.INCOME)
    book.open_account("Cash", AccountKind.ASSET)
    book.open_account("Owner's Equity", AccountKind.EQUITY)

    book.post(
        "seed",
        [
            Posting("Cash", Direction.DEBIT, Money(10_000)),
            Posting("Owner's Equity", Direction.CREDIT, Money(10_000)),
        ],
    )
    book.post(
        "financed equipment",
        [
            Posting("Cash", Direction.DEBIT, Money(3_000)),
            Posting("Bank Loan", Direction.CREDIT, Money(3_000)),
        ],
    )
    book.post(
        "sale",
        [
            Posting("Cash", Direction.DEBIT, Money(500)),
            Posting("Sales", Direction.CREDIT, Money(500)),
        ],
    )

    posting_order = [a.name for a in book.accounts()]
    report_order = [row.account for row in book.trial_balance().rows]

    assert report_order != posting_order
    assert report_order == ["Cash", "Bank Loan", "Owner's Equity", "Sales"]


@pytest.mark.parametrize("cents", [-500, 0])
def test_non_positive_amount_rejected(cents):
    """PO-8: ADR 0001 upheld at the ledger boundary -- zero and negative
    amounts are refused with `InvalidAmount`, with no state change."""
    book = Ledger()
    book.open_account("Cash", AccountKind.ASSET)
    book.open_account("Owner's Equity", AccountKind.EQUITY)

    with pytest.raises(InvalidAmount):
        book.post(
            "bad amount",
            [
                Posting("Cash", Direction.DEBIT, Money(cents)),
                Posting("Owner's Equity", Direction.CREDIT, Money(cents)),
            ],
        )

    cash = _account(book, "Cash")
    equity = _account(book, "Owner's Equity")

    assert cash.balance == Money(0)
    assert equity.balance == Money(0)
    assert cash.history() == []
    assert equity.history() == []


def test_non_positive_amount_rejected_when_not_first_posting():
    """PO-8 hardening: a mutant that only validates `postings[0]` would pass
    the parametrized test above (both postings there are invalid). Here the
    first posting is valid and only a later one is zero/negative."""
    book = Ledger()
    book.open_account("Cash", AccountKind.ASSET)
    book.open_account("Owner's Equity", AccountKind.EQUITY)

    with pytest.raises(InvalidAmount):
        book.post(
            "bad later posting",
            [
                Posting("Cash", Direction.DEBIT, Money(1_000)),
                Posting("Owner's Equity", Direction.CREDIT, Money(0)),
            ],
        )

    cash = _account(book, "Cash")
    equity = _account(book, "Owner's Equity")

    assert cash.balance == Money(0)
    assert equity.balance == Money(0)
    assert cash.history() == []
    assert equity.history() == []


def test_open_account_rejects_kind_that_is_not_an_accountkind():
    """BLOCKER: `open_account("Cash", "asset")` must fail loudly at the call
    site with a clear, named error -- not defer to a bare `KeyError` out of
    `trial_balance()`."""
    book = Ledger()

    with pytest.raises(TypeError):
        book.open_account("Cash", "asset")

    assert book.accounts() == []


def test_open_account_rejects_empty_name():
    book = Ledger()

    with pytest.raises(ValueError):
        book.open_account("", AccountKind.ASSET)

    assert book.accounts() == []


def test_duplicate_account_rejected_without_mutating_state():
    """MAJOR: `DuplicateAccount` had zero coverage. The existing account and
    its history/balance must survive the rejected re-open untouched."""
    book = Ledger()
    book.open_account("Cash", AccountKind.ASSET)
    book.open_account("Owner's Equity", AccountKind.EQUITY)
    book.post(
        "seed",
        [
            Posting("Cash", Direction.DEBIT, Money(1_000)),
            Posting("Owner's Equity", Direction.CREDIT, Money(1_000)),
        ],
    )
    cash_before = _account(book, "Cash")
    balance_before = cash_before.balance
    history_before = cash_before.history()

    with pytest.raises(DuplicateAccount):
        book.open_account("Cash", AccountKind.LIABILITY)

    cash_after = _account(book, "Cash")
    assert cash_after is cash_before
    assert cash_after.kind == AccountKind.ASSET
    assert cash_after.balance == balance_before
    assert cash_after.history() == history_before


def test_unknown_account_rejected_without_mutating_state():
    """MAJOR: `UnknownAccount` had zero coverage. Posting to an account that
    was never opened must be refused, leaving the known account untouched."""
    book = Ledger()
    book.open_account("Cash", AccountKind.ASSET)

    with pytest.raises(UnknownAccount):
        book.post(
            "typo",
            [
                Posting("Cash", Direction.DEBIT, Money(100)),
                Posting("Csah", Direction.CREDIT, Money(100)),
            ],
        )

    cash = _account(book, "Cash")
    assert cash.balance == Money(0)
    assert cash.history() == []


def test_fewer_than_two_postings_rejected_without_mutating_state():
    """MAJOR: the `UnbalancedEntry` branch for fewer than two postings is
    distinct from (and previously untested separately from) the
    debits-!= -credits branch."""
    book = Ledger()
    book.open_account("Cash", AccountKind.ASSET)

    with pytest.raises(UnbalancedEntry):
        book.post("lonely posting", [Posting("Cash", Direction.DEBIT, Money(100))])

    cash = _account(book, "Cash")
    assert cash.balance == Money(0)
    assert cash.history() == []


def test_currency_mismatch_rejected_without_mutating_state():
    """MAJOR: the currency-mismatch `ValueError` had zero coverage."""
    book = Ledger()
    book.open_account("Cash", AccountKind.ASSET)
    book.open_account("Owner's Equity", AccountKind.EQUITY)

    with pytest.raises(ValueError):
        book.post(
            "wrong currency",
            [
                Posting("Cash", Direction.DEBIT, Money(100, "EUR")),
                Posting("Owner's Equity", Direction.CREDIT, Money(100, "EUR")),
            ],
        )

    cash = _account(book, "Cash")
    equity = _account(book, "Owner's Equity")
    assert cash.balance == Money(0)
    assert equity.balance == Money(0)
    assert cash.history() == []
    assert equity.history() == []


def test_report_order_ties_broken_alphabetically_within_kind():
    """MINOR: with two accounts of the same kind, the tie-break is the
    account name, not insertion order -- opened in reverse-alphabetical
    order here so the test would fail if rows merely echoed posting order."""
    book = Ledger()
    book.open_account("Cash", AccountKind.ASSET)
    book.open_account("Bank", AccountKind.ASSET)
    book.open_account("Owner's Equity", AccountKind.EQUITY)

    book.post(
        "seed cash",
        [
            Posting("Cash", Direction.DEBIT, Money(1_000)),
            Posting("Owner's Equity", Direction.CREDIT, Money(1_000)),
        ],
    )
    book.post(
        "seed bank",
        [
            Posting("Bank", Direction.DEBIT, Money(500)),
            Posting("Owner's Equity", Direction.CREDIT, Money(500)),
        ],
    )

    report_order = [row.account for row in book.trial_balance().rows]
    assert report_order == ["Bank", "Cash", "Owner's Equity"]


def test_ledger_account_public_surface_cannot_break_invariants():
    """MINOR: `name`/`kind`/`currency` are read-only, like `balance` already
    was, and `history()` hands back a copy -- so nothing reachable through
    `LedgerAccount`'s own attributes can reclassify an account after opening
    or mutate its recorded history from outside `_apply()`. This test covers
    only `LedgerAccount`'s public surface, not `Ledger`'s or `Posting`'s --
    see `test_direction_typo_rejected_...` and
    `test_currency_reassignment_mid_life_...` below for those."""
    book = Ledger()
    book.open_account("Cash", AccountKind.ASSET)
    cash = _account(book, "Cash")

    with pytest.raises(AttributeError):
        cash.name = "Not Cash"
    with pytest.raises(AttributeError):
        cash.kind = AccountKind.LIABILITY
    with pytest.raises(AttributeError):
        cash.currency = "EUR"
    with pytest.raises(AttributeError):
        cash.balance = Money(999)

    history_copy = cash.history()
    history_copy.append((Direction.DEBIT, Money(1)))
    assert cash.history() == []


def test_same_account_twice_in_one_entry_applies_both_postings():
    """OQ-3: the same account may appear in more than one posting of a single
    entry; each posting is applied in sequence and the entry still balances.
    This is a characterisation test -- it pins the current, deliberate
    behaviour (a compound entry splitting one side across several lines is
    ordinary bookkeeping), it does not assert a new requirement."""
    book = Ledger()
    book.open_account("Cash", AccountKind.ASSET)
    book.open_account("Owner's Equity", AccountKind.EQUITY)

    entry = book.post(
        "compound investment",
        [
            Posting("Cash", Direction.DEBIT, Money(3_000)),
            Posting("Cash", Direction.DEBIT, Money(2_000)),
            Posting("Owner's Equity", Direction.CREDIT, Money(5_000)),
        ],
    )

    assert isinstance(entry, JournalEntry)
    assert len(entry.postings) == 3

    cash = _account(book, "Cash")
    equity = _account(book, "Owner's Equity")

    assert cash.balance == Money(5_000)
    assert cash.history() == [
        (Direction.DEBIT, Money(3_000)),
        (Direction.DEBIT, Money(2_000)),
    ]
    assert equity.balance == Money(-5_000)

    rows = book.trial_balance().rows
    assert len(rows) == 2
    assert sum(row.debit.cents - row.credit.cents for row in rows) == 0


def test_direction_typo_rejected_without_mutating_state():
    """BLOCKER 1 regression: `post()` sums debits with
    `p.direction is Direction.DEBIT` and credits with
    `p.direction is Direction.CREDIT`. A `direction` that is neither -- e.g.
    a bare string like `"debit"` instead of `Direction.DEBIT`, the same kind
    of typo `open_account`'s `AccountKind` isinstance guard already catches
    for `kind` -- fell into NEITHER total, so `total_debits == total_credits`
    passed trivially as `0 == 0`. `_apply`'s old else-fallback then treated
    every non-DEBIT value as a CREDIT, so the entry was accepted and both
    accounts were debited by mistake, leaving the ledger permanently out of
    balance. `post()` must reject this with `TypeError` before mutating
    anything."""
    book = Ledger()
    book.open_account("Cash", AccountKind.ASSET)
    book.open_account("Owner's Equity", AccountKind.EQUITY)

    with pytest.raises(TypeError):
        book.post(
            "typo'd directions",
            [
                Posting("Cash", "debit", Money(10_000)),
                Posting("Owner's Equity", "credit", Money(10_000)),
            ],
        )

    cash = _account(book, "Cash")
    equity = _account(book, "Owner's Equity")
    assert cash.balance == Money(0)
    assert equity.balance == Money(0)
    assert cash.history() == []
    assert equity.history() == []
    assert book.trial_balance().is_balanced


def test_currency_reassignment_mid_life_cannot_desync_apply_loop():
    """WARNING 2 regression: `Ledger.currency` used to be a plain writable
    attribute while `LedgerAccount.currency` is a read-only property fixed
    at `open_account` time. Reassigning `ledger.currency` mid-life decoupled
    `post()`'s currency-validation pass (which reads the new value) from the
    currency an already-open account was opened with (which never changes),
    so `Money.__add__` raised from INSIDE the apply loop -- after some
    postings had already been applied -- leaving partial state: one account
    debited with a history row, the other untouched, and the trial balance
    left out of balance. `Ledger.currency` must be read-only so this
    desync can no longer happen."""
    book = Ledger()
    book.open_account("Cash", AccountKind.ASSET)

    with pytest.raises(AttributeError):
        book.currency = "EUR"

    assert book.currency == "USD"
    cash = _account(book, "Cash")
    assert cash.balance == Money(0)
    assert cash.history() == []


def test_currency_mismatch_rejected_when_invalid_leg_is_not_first():
    """GAP-1 (evidence gap, auditor-directed): the existing
    `test_currency_mismatch_rejected_without_mutating_state` posts EUR on
    BOTH legs, so deleting the ledger's own currency-validation pass would
    still pass the suite -- `Money.__add__`'s own currency check happens to
    raise from inside the apply loop on the *first* posting, before any
    mutation occurs, masking the missing pass. Here `Cash` posts in the
    ledger's own USD (its first leg, valid) and only the *second*, non-first
    leg (`Owner's Equity`) is the mismatched EUR posting, so the ledger's own
    currency-validation loop -- a separate pass over every posting, run
    before the apply loop -- is what must raise, with its own message and no
    partial state."""
    book = Ledger()
    book.open_account("Cash", AccountKind.ASSET)
    book.open_account("Owner's Equity", AccountKind.EQUITY)

    with pytest.raises(
        ValueError, match=r"currency mismatch: posting to .* is EUR, ledger is USD"
    ):
        book.post(
            "wrong currency, not first",
            [
                Posting("Cash", Direction.DEBIT, Money(100, "USD")),
                Posting("Owner's Equity", Direction.CREDIT, Money(100, "EUR")),
            ],
        )

    cash = _account(book, "Cash")
    equity = _account(book, "Owner's Equity")
    assert cash.balance == Money(0)
    assert equity.balance == Money(0)
    assert cash.history() == []
    assert equity.history() == []
    assert book.trial_balance().is_balanced


def test_zero_postings_rejected():
    """GAP-2 (evidence gap, auditor-directed): the existing
    `test_fewer_than_two_postings_rejected_without_mutating_state` posts a
    single posting, which the debits-!=-credits pass would also reject with
    the SAME `UnbalancedEntry` type -- so deleting the `len(postings) < 2`
    guard specifically would still pass the suite, and `post("empty", [])`
    would then succeed (an empty sum of debits trivially equals an empty sum
    of credits: `0 == 0`). An entry with zero postings must still be refused
    by the `len(postings) < 2` guard, with no state change."""
    book = Ledger()
    book.open_account("Cash", AccountKind.ASSET)

    with pytest.raises(UnbalancedEntry):
        book.post("empty", [])

    cash = _account(book, "Cash")
    assert cash.balance == Money(0)
    assert cash.history() == []
