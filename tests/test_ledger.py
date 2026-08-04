import ast
import inspect
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

import ledger.ledger as ledger_module
from ledger import (
    AccountKind,
    Direction,
    DuplicateAccount,
    Ledger,
    LedgerAccount,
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
    `InvalidAmount` exception type -- never the `Account` class itself.

    WARNING 3 (auditor-directed hardening): the previous guard matched only
    a bare `ast.ImportFrom` with `module == "account"`, which is one of many
    ways Python can reach the same module. It missed at least four other
    spellings that would have loaded (and could have bound `Account` from)
    `account.py` undetected: an absolute import
    (`from ledger.account import Account`), an aliased module import
    (`import ledger.account as _a`), a relative module import
    (`from . import account`), and a dynamic import
    (`importlib.import_module("ledger.account")`). This guard recognizes
    every one of those forms, however the module is spelled, and asserts
    that the only name ever bound from it is `InvalidAmount`, that the
    `account` submodule itself is never imported wholesale, and that no
    dynamic import targets it either."""
    tree = ast.parse(inspect.getsource(ledger_module))

    def _is_account_module(module_name: str) -> bool:
        return module_name == "account" or module_name.rsplit(".", 1)[-1] == "account"

    imported_from_account: set[str] = set()
    whole_module_imports: list[str] = []
    dynamic_imports: list[str] = []

    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom):
            if node.module is not None and _is_account_module(node.module):
                # `from account import ...` / `from ledger.account import ...`
                imported_from_account.update(alias.name for alias in node.names)
            elif node.module is None and node.level >= 1:
                # `from . import account` / `from .. import account`
                whole_module_imports.extend(
                    alias.name for alias in node.names if alias.name == "account"
                )
        elif isinstance(node, ast.Import):
            # `import account` / `import ledger.account [as _a]`
            whole_module_imports.extend(
                alias.name for alias in node.names if _is_account_module(alias.name)
            )
        elif isinstance(node, ast.Call):
            func = node.func
            calls_import_module = (
                isinstance(func, ast.Attribute) and func.attr == "import_module"
            ) or (isinstance(func, ast.Name) and func.id == "import_module")
            if calls_import_module and node.args:
                first_arg = node.args[0]
                if (
                    isinstance(first_arg, ast.Constant)
                    and isinstance(first_arg.value, str)
                    and _is_account_module(first_arg.value)
                ):
                    dynamic_imports.append(first_arg.value)

    assert imported_from_account == {"InvalidAmount"}
    assert whole_module_imports == []
    assert dynamic_imports == []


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


def test_open_account_rejects_non_string_name():
    """WARNING (cycle 5, auditor-directed): the existing empty-name test
    above only exercises `not name` on an empty string, which a weaker
    `if not name:` guard (dropping the `isinstance(name, str)` half) would
    also reject -- so it cannot distinguish `open_account`'s type check
    from that weaker one. A non-string, *truthy* name (`not 123` is
    `False`) tells the two apart: with only `if not name:`,
    `open_account(123, AccountKind.ASSET)` would be accepted and stored as
    a chart-of-accounts key, and `trial_balance()` would later die trying
    to compare that `int` against other accounts' `str` names in its sort
    key -- exactly the bare, unnamed crash `open_account`'s own docstring
    says this guard exists to prevent."""
    book = Ledger()

    with pytest.raises(ValueError):
        book.open_account(123, AccountKind.ASSET)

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
    """BLOCKER 1 regression -- rewritten under auditor direction (WARNING 1,
    cycle 3). The original version of this test typo'd the direction on
    BOTH of its two legs, so the very FIRST posting `post()` ever looked at
    was already invalid. Under the hardened `_apply` alone -- with
    `post()`'s own direction guard deleted entirely -- that first invalid
    leg raises `TypeError` immediately, before anything can be mutated, so
    the "no balance moved, no history appended" assertions passed whether
    or not `post()`'s own guard ever ran at all (verified: deleting only
    `post()`'s direction guard, keeping `_apply`'s hardened else-branch,
    still left the full suite green).

    This version's first leg (`Cash`) carries a genuinely valid direction
    and would really be applied if reached; the typo'd leg (`Owner's
    Equity`) is second; a third, entirely valid leg (`Bank Loan`) makes
    total debits equal total credits even though the typo'd leg
    contributes to neither side, so a missing guard cannot be masked by the
    totals check rejecting the entry for an unrelated reason. If `post()`'s
    own direction guard is missing, `Cash` is debited and gets a history
    row before the typo'd second leg is ever reached -- exactly the partial
    mutation this test exists to catch."""
    book = Ledger()
    book.open_account("Cash", AccountKind.ASSET)
    book.open_account("Owner's Equity", AccountKind.EQUITY)
    book.open_account("Bank Loan", AccountKind.LIABILITY)

    with pytest.raises(TypeError):
        book.post(
            "typo'd direction, not first",
            [
                Posting("Cash", Direction.DEBIT, Money(10_000)),
                Posting("Owner's Equity", "credit", Money(10_000)),
                Posting("Bank Loan", Direction.CREDIT, Money(10_000)),
            ],
        )

    cash = _account(book, "Cash")
    equity = _account(book, "Owner's Equity")
    loan = _account(book, "Bank Loan")
    assert cash.balance == Money(0)
    assert equity.balance == Money(0)
    assert loan.balance == Money(0)
    assert cash.history() == []
    assert equity.history() == []
    assert loan.history() == []
    assert book.trial_balance().is_balanced


def test_amount_duck_type_rejected_without_mutating_state():
    """BLOCKER 2 regression (cycle 3): `Posting.amount` is annotated
    `Money`, but nothing checked it -- any object with a `.cents` and a
    `.currency` duck-typed its way through every validation pass (the
    positive-amount check, the account check, the currency check, and the
    totals check itself), and was only caught once `Money.__post_init__`
    raised from INSIDE the apply loop, after earlier legs of the same
    entry had already been applied.

    Shape matches the auditor's own verified reproduction: the first leg
    (`Cash`) carries a real `Money` amount and would really be applied if
    reached; the non-`Money` legs come later. `Bank Loan`'s duck-typed
    amount (`cents=0.5`) and `Owner's Equity`'s (`cents=100.5`) are chosen
    so the totals check (`100 + 0.5 == 100.5`, comparing `.cents` values
    alone) passes, so a missing type guard cannot be masked by the totals
    check rejecting the entry as unbalanced for an unrelated reason. If
    `post()` does not check `isinstance(posting.amount, Money)` before
    mutating anything, `Cash` is debited and gets a history row before the
    bad second leg is ever reached -- exactly the partial mutation this
    test exists to catch."""
    book = Ledger()
    book.open_account("Cash", AccountKind.ASSET)
    book.open_account("Bank Loan", AccountKind.LIABILITY)
    book.open_account("Owner's Equity", AccountKind.EQUITY)

    with pytest.raises(TypeError):
        book.post(
            "duck-typed amount with float cents",
            [
                Posting("Cash", Direction.DEBIT, Money(100)),
                Posting(
                    "Bank Loan",
                    Direction.DEBIT,
                    SimpleNamespace(cents=0.5, currency="USD"),
                ),
                Posting(
                    "Owner's Equity",
                    Direction.CREDIT,
                    SimpleNamespace(cents=100.5, currency="USD"),
                ),
            ],
        )

    cash = _account(book, "Cash")
    loan = _account(book, "Bank Loan")
    equity = _account(book, "Owner's Equity")
    assert cash.balance == Money(0)
    assert loan.balance == Money(0)
    assert equity.balance == Money(0)
    assert cash.history() == []
    assert loan.history() == []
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


class _SpoofedMoney(Money):
    """A `Money` subclass that would raise if the apply loop's arithmetic
    ever invoked its `__radd__` -- used by
    `test_money_subclass_rejected_before_mutating_state` below to prove
    WARNING 1 (cycle 4) is closed at the root, not merely relocated.
    `Money` itself defines no `__radd__`, so a subclass that does takes
    reflected-operand priority over `Money.__add__` in an expression like
    `self._balance + amount`."""

    def __radd__(self, other):  # pragma: no cover - must never be called
        raise RuntimeError("__radd__ must never be called")


def test_money_subclass_rejected_before_mutating_state():
    """WARNING 1 (auditor-directed, cycle 4): `Posting.amount` is annotated
    `Money`, but a genuine `Money` *subclass* passes
    `isinstance(x, Money)` -- the check `post()` used to make -- while its
    arithmetic remains entirely under the caller's control. Two vectors
    were reproduced: a subclass defining `__radd__` (see `_SpoofedMoney`
    above) raises `RuntimeError` from inside the apply loop via reflected-
    operand priority, and a subclass overriding `__post_init__` to skip the
    "cents must be an int" check can carry a `float` `.cents` straight past
    every check that only reads `.cents`/`.currency` and then raise out of
    `Money.__post_init__` when a fresh `Money` is built from it -- in both
    cases *after* an earlier, genuinely valid leg of the same entry has
    already been applied. `post()` now checks
    `type(posting.amount) is Money` (identity of type, not `isinstance`),
    which rejects any subclass before anything is mutated. Shape matches
    the other two-loop regression tests: `Cash`'s leg is a genuine `Money`
    and would really be applied if reached; the subclass leg is second."""
    book = Ledger()
    book.open_account("Cash", AccountKind.ASSET)
    book.open_account("Owner's Equity", AccountKind.EQUITY)

    spoofed_amount = _SpoofedMoney(10_000)
    assert isinstance(spoofed_amount, Money)
    assert type(spoofed_amount) is not Money

    with pytest.raises(TypeError):
        book.post(
            "money subclass with hostile __radd__",
            [
                Posting("Cash", Direction.DEBIT, Money(10_000)),
                Posting("Owner's Equity", Direction.CREDIT, spoofed_amount),
            ],
        )

    cash = _account(book, "Cash")
    equity = _account(book, "Owner's Equity")
    assert cash.balance == Money(0)
    assert equity.balance == Money(0)
    assert cash.history() == []
    assert equity.history() == []
    assert book.trial_balance().is_balanced


class _HostileCents(int):
    """An `int` subclass that would raise if `_apply`'s arithmetic ever
    negated it -- used by
    `test_money_with_hostile_cents_subclass_rejected_before_mutating_state`
    below to prove WARNING 1 (cycle 5) is closed at the root. `type(x) is
    Money` rejects a `Money` *subclass*, but `Money.__post_init__` only
    checks `isinstance(self.cents, int)`, so a genuine, non-subclassed
    `Money` can still carry an `int` *subclass* as `.cents`."""

    def __neg__(self):  # pragma: no cover - must never be called
        raise RuntimeError("__neg__ must never be called")


def test_money_with_hostile_cents_subclass_rejected_before_mutating_state():
    """WARNING 1 (auditor-directed, cycle 5): `post()`'s `type(posting.amount)
    is Money` check stops one type level short. `Money.__post_init__`
    validates `.cents` with `isinstance(self.cents, int)` -- the same loose
    check WARNING 1 (cycle 4) rejected one level up -- so an `int`
    *subclass* rides through as the `.cents` of a genuine `Money`:
    `Money(_HostileCents(150), "USD")` passes `type(amt) is Money` (it is
    not a `Money` subclass at all) while `amt.cents` is not identically
    `int`. `_apply`'s negation (`-amount.cents` for a credit) would then
    invoke `_HostileCents.__neg__` mid-loop, after `Cash`'s leg has already
    been applied. `post()` now also checks `type(posting.amount.cents) is
    int`, which rejects this before anything is mutated. Shape matches the
    other two-loop regression tests: `Cash`'s leg is a genuine `Money` and
    would really be applied if reached; the hostile-cents leg is second."""
    book = Ledger()
    book.open_account("Cash", AccountKind.ASSET)
    book.open_account("Owner's Equity", AccountKind.EQUITY)

    hostile_amount = Money(_HostileCents(150), "USD")
    assert type(hostile_amount) is Money
    assert hostile_amount.cents > 0
    assert type(hostile_amount.cents) is not int

    with pytest.raises(TypeError):
        book.post(
            "money with hostile int-subclass cents",
            [
                Posting("Cash", Direction.DEBIT, Money(150)),
                Posting("Owner's Equity", Direction.CREDIT, hostile_amount),
            ],
        )

    cash = _account(book, "Cash")
    equity = _account(book, "Owner's Equity")
    assert cash.balance == Money(0)
    assert equity.balance == Money(0)
    assert cash.history() == []
    assert equity.history() == []
    assert book.trial_balance().is_balanced


def test_direction_isinstance_spoof_rejected_without_mutating_state():
    """WARNING 3 (auditor-directed, cycle 4): the only existing direction
    typo test (`test_direction_typo_rejected_without_mutating_state`) uses
    the plain string `"credit"`, which a weaker `isinstance(x, Direction)`
    check also rejects -- so it cannot distinguish `post()`'s identity
    check from that weaker check. `_apply`'s own docstring names
    `unittest.mock.Mock(spec=Direction)` as exactly what the identity check
    exists to stop: it passes `isinstance(x, Direction)` (that is what
    `spec=` buys it) while being identical to no real `Direction` member.
    Shape matches the other direction test: a genuinely valid first leg
    (`Cash`), the spoofed leg second (`Owner's Equity`), and a third valid
    leg (`Bank Loan`) so the totals check cannot mask a missing guard by
    rejecting the entry as unbalanced for an unrelated reason."""
    book = Ledger()
    book.open_account("Cash", AccountKind.ASSET)
    book.open_account("Owner's Equity", AccountKind.EQUITY)
    book.open_account("Bank Loan", AccountKind.LIABILITY)

    spoofed_direction = Mock(spec=Direction)
    assert isinstance(spoofed_direction, Direction)
    assert spoofed_direction is not Direction.DEBIT
    assert spoofed_direction is not Direction.CREDIT

    with pytest.raises(TypeError):
        book.post(
            "isinstance-spoofed direction, not first",
            [
                Posting("Cash", Direction.DEBIT, Money(10_000)),
                Posting("Owner's Equity", spoofed_direction, Money(10_000)),
                Posting("Bank Loan", Direction.CREDIT, Money(10_000)),
            ],
        )

    cash = _account(book, "Cash")
    equity = _account(book, "Owner's Equity")
    loan = _account(book, "Bank Loan")
    assert cash.balance == Money(0)
    assert equity.balance == Money(0)
    assert loan.balance == Money(0)
    assert cash.history() == []
    assert equity.history() == []
    assert loan.history() == []
    assert book.trial_balance().is_balanced


def test_open_account_rejects_isinstance_spoofed_kind():
    """WARNING 2 / WARNING 3 sibling (auditor-directed, cycle 4):
    `open_account` used `isinstance(kind, AccountKind)` -- the exact class
    of check WARNING 3 (cycle 2) already replaced for `Direction`, and for
    the same reason. Reproduced before this fix:
    `open_account("Cash", Mock(spec=AccountKind))` was ACCEPTED, and
    `trial_balance()` then raised a bare `KeyError(<Mock ...>)` --
    precisely what `open_account`'s own docstring says this guard exists
    to prevent. The guard is now membership by identity
    (`any(kind is member for member in AccountKind)`), which a spoofed
    `Mock(spec=AccountKind)` cannot pass."""
    book = Ledger()
    spoofed_kind = Mock(spec=AccountKind)
    assert isinstance(spoofed_kind, AccountKind)

    with pytest.raises(TypeError):
        book.open_account("Cash", spoofed_kind)

    assert book.accounts() == []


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


class _HostileAccountKey(str):
    """A `str` subclass whose `__eq__` answers differently on different
    calls -- used by `test_hostile_account_subclass_rejected_before_
    mutating_state` below to prove WARNING 2 (auditor-directed, cycle 6) is
    closed at the root. `type(x) is str` rejects it outright; without that
    guard, this key can answer "found" for `post()`'s own
    membership/lookup checks and then "not found" once the apply loop
    reaches it, clearing every check above and then raising a bare
    `KeyError` mid-loop."""

    def __init__(self, *args, **kwargs):
        super().__init__()
        self._calls = 0

    def __eq__(self, other):
        self._calls += 1
        return self._calls <= 2

    def __hash__(self):
        return hash(str.__str__(self))


def test_hostile_account_subclass_rejected_before_mutating_state():
    """WARNING 2 (auditor-directed, cycle 6): reproduced before this fix --
    a hostile `str` subclass posted to `Owner's Equity` answers `True` to
    the membership check and the currency-lookup check (both of which run
    before the apply loop), then `False` the third time it is compared,
    which is inside the apply loop, raising a bare `KeyError` there. With
    `Cash`'s genuinely valid first leg already applied by that point, this
    left `Cash` at +150 with one history row and `Owner's Equity` untouched
    -- verified by direct reproduction against the unfixed code. `post()`
    now checks `type(posting.account) is str` before any of those lookups
    run, which rejects the hostile subclass before anything is mutated."""
    book = Ledger()
    book.open_account("Cash", AccountKind.ASSET)
    book.open_account("Owner's Equity", AccountKind.EQUITY)

    hostile_account = _HostileAccountKey("Owner's Equity")
    assert type(hostile_account) is not str
    assert isinstance(hostile_account, str)

    with pytest.raises(TypeError):
        book.post(
            "hostile str-subclass account, second leg",
            [
                Posting("Cash", Direction.DEBIT, Money(150)),
                Posting(hostile_account, Direction.CREDIT, Money(150)),
            ],
        )

    cash = _account(book, "Cash")
    equity = _account(book, "Owner's Equity")
    assert cash.balance == Money(0)
    assert equity.balance == Money(0)
    assert cash.history() == []
    assert equity.history() == []
    assert book.trial_balance().is_balanced


def test_open_account_returns_the_opened_account():
    """W3-1 (evidence gap, auditor-directed cycle 6): `open_account`'s
    documented `-> LedgerAccount` return is otherwise undefended -- every
    other test discards the return value and looks the account up again via
    `book.accounts()`, so a mutant that returns `None` (or anything else)
    instead of the opened account survives the suite untouched."""
    book = Ledger()

    cash = book.open_account("Cash", AccountKind.ASSET)

    assert isinstance(cash, LedgerAccount)
    assert cash is _account(book, "Cash")
    assert cash.name == "Cash"
    assert cash.kind == AccountKind.ASSET
    assert cash.currency == "USD"
    assert cash.balance == Money(0)


def test_journal_entry_postings_is_a_tuple():
    """W3-2 (evidence gap, auditor-directed cycle 6): matches the sibling
    pin `test_trial_balance_rows_is_a_tuple` in test_trial_balance.py --
    `JournalEntry.postings` stays a `tuple`, not whatever mutable sequence
    the caller happened to pass in, so a mutant that drops `post()`'s own
    `postings = tuple(postings)` conversion and stores the caller's `list`
    as-is survives the suite untouched."""
    book = Ledger()
    book.open_account("Cash", AccountKind.ASSET)
    book.open_account("Owner's Equity", AccountKind.EQUITY)

    entry = book.post(
        "seed",
        [
            Posting("Cash", Direction.DEBIT, Money(1_000)),
            Posting("Owner's Equity", Direction.CREDIT, Money(1_000)),
        ],
    )

    assert isinstance(entry.postings, tuple)
    assert not isinstance(entry.postings, list)


def test_non_default_currency_ledger_end_to_end():
    """W3-3 (evidence gap, auditor-directed cycle 6): every other test in
    this suite uses the default `Ledger()` (USD), so `trial_balance()`
    hardcoding the literal `"USD"` into its returned `TrialBalance`'s
    `currency` -- instead of reading `self.currency` -- survives the suite
    with zero non-USD coverage anywhere in it. Opens accounts, posts a
    balanced entry, and reads the trial balance on a EUR ledger end to
    end."""
    book = Ledger(currency="EUR")
    book.open_account("Cash", AccountKind.ASSET)
    book.open_account("Owner's Equity", AccountKind.EQUITY)

    entry = book.post(
        "owner investment",
        [
            Posting("Cash", Direction.DEBIT, Money(10_000, "EUR")),
            Posting("Owner's Equity", Direction.CREDIT, Money(10_000, "EUR")),
        ],
    )

    assert entry.postings[0].amount.currency == "EUR"

    cash = _account(book, "Cash")
    equity = _account(book, "Owner's Equity")
    assert cash.currency == "EUR"
    assert cash.balance == Money(10_000, "EUR")
    assert equity.balance == Money(-10_000, "EUR")

    tb = book.trial_balance()
    assert tb.currency == "EUR"
    assert tb.total_debits == Money(10_000, "EUR")
    assert tb.total_credits == Money(10_000, "EUR")
    assert tb.is_balanced
    assert tb["Cash"] == Money(10_000, "EUR")


def test_invalid_amount_message_does_not_overflow_at_extreme_magnitude():
    """W3-4 (evidence gap, auditor-directed cycle 6): a previous cycle fixed
    `InvalidAmount`'s message construction in `post()`'s positive-amount
    check, which used to format the offending amount via `Money.__str__`
    (`f"...{posting.amount}"`, itself `f"{cents / 100:.2f} ..."`) --
    dividing an extreme-magnitude `cents` by 100 as a `float` can itself
    raise `OverflowError`, masking the `InvalidAmount` this check exists to
    raise in the first place. The fix formats `.cents` and `.currency`
    directly instead, never dividing. This magnitude is chosen to overflow
    `int.__truediv__`'s float conversion (verified in this interpreter:
    `10**400 / 100` raises `OverflowError`), so this test dies if the fix
    is reverted to formatting via `Money.__str__`."""
    book = Ledger()
    book.open_account("Cash", AccountKind.ASSET)
    book.open_account("Owner's Equity", AccountKind.EQUITY)

    huge_negative = -(10**400)
    with pytest.raises(OverflowError):
        huge_negative / 100  # sanity: division alone overflows, per the docstring

    with pytest.raises(InvalidAmount):
        book.post(
            "extreme magnitude non-positive amount",
            [
                Posting("Cash", Direction.DEBIT, Money(huge_negative)),
                Posting("Owner's Equity", Direction.CREDIT, Money(huge_negative)),
            ],
        )

    cash = _account(book, "Cash")
    equity = _account(book, "Owner's Equity")
    assert cash.balance == Money(0)
    assert equity.balance == Money(0)
    assert cash.history() == []
    assert equity.history() == []
