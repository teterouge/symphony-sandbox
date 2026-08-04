"""The double-entry `Ledger` aggregate.

Design decisions are recorded in
``docs/decisions/0001-non-positive-amounts.md`` and
``docs/decisions/0002-trial-balance-return-shape.md`` and are settled, not
re-openable here. In short:

* An entry is a memo plus two or more unsigned, directed postings
  (``docs/decisions/0001-non-positive-amounts.md``: an amount is always a
  strictly positive magnitude, direction is carried by the operation).
* An account's classification (``AccountKind``) is supplied at
  ``open_account`` time and owned by the ``Ledger``, not by ``Account``.
* ``Ledger`` does not store ``Account`` instances -- it keeps its own
  ``LedgerAccount`` records with a *signed* balance, because crediting an
  equity or liability account from zero is normal double-entry behaviour
  that ``Account.withdraw``'s ``InsufficientFunds`` guard would wrongly
  refuse. The ``Account`` *class* is not imported or used here -- only the
  shared ``InvalidAmount`` exception type is imported from ``.account``,
  which necessarily loads that module.
* ``post()`` validates the entire entry before mutating any state, so a
  rejected entry leaves every balance and every history byte-identical.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from enum import Enum

# `InvalidAmount` is imported from `.account`, not the `Account` class. This
# is the one deliberate exception to "ledger.py does not import account.py":
# importing the exception type keeps "invalid amount" a single meaning across
# the package without touching `Account`'s behaviour or importing `Account`
# itself. The positive-amount check below is otherwise defined locally.
from .account import InvalidAmount
from .money import Money
from .trial_balance import TrialBalance, TrialBalanceRow


class AccountKind(Enum):
    """An account's classification in the chart of accounts.

    Declared in report order -- asset, liability, equity, income, expense.
    ``Ledger.trial_balance()`` derives row order from this declaration order
    directly (via ``enumerate``), so report order cannot drift from the enum.
    """

    ASSET = "asset"
    LIABILITY = "liability"
    EQUITY = "equity"
    INCOME = "income"
    EXPENSE = "expense"


class Direction(Enum):
    DEBIT = "debit"
    CREDIT = "credit"


@dataclass(frozen=True)
class Posting:
    account: str
    direction: Direction
    amount: Money


@dataclass(frozen=True)
class JournalEntry:
    memo: str
    postings: tuple[Posting, ...]


class UnbalancedEntry(ValueError):
    """A journal entry's total debits and total credits do not agree.

    Also raised for an entry with fewer than two postings: a single posting
    cannot balance against anything, so it is unbalanced by construction.
    """


class UnknownAccount(ValueError):
    """A posting names an account that has not been opened on this ledger."""


class DuplicateAccount(ValueError):
    """``open_account`` was called with a name that is already open."""


class LedgerAccount:
    """One account within a `Ledger`'s chart of accounts.

    Unlike `Account`, the balance is signed in cents -- positive is a debit
    balance -- and nothing here enforces non-negativity: crediting an equity
    account from a zero balance is a normal double-entry operation, not an
    overdraft. History is append-only, mirroring `Account.history()`.
    """

    def __init__(self, name: str, kind: AccountKind, currency: str) -> None:
        self._name = name
        self._kind = kind
        self._currency = currency
        self._balance = Money(0, currency)
        self._history: list[tuple[Direction, Money]] = []

    @property
    def name(self) -> str:
        return self._name

    @property
    def kind(self) -> AccountKind:
        return self._kind

    @property
    def currency(self) -> str:
        return self._currency

    @property
    def balance(self) -> Money:
        return self._balance

    def history(self) -> list[tuple[Direction, Money]]:
        return list(self._history)

    def _apply(self, direction: Direction, amount: Money) -> None:
        """Apply one already-validated posting. Not part of the public API --
        callers go through `Ledger.post()`, which validates the whole entry
        first so this never runs on a partially-valid entry. Once `post()`'s
        validation has passed, this method cannot raise for any input.

        `direction` must already be identically `Direction.DEBIT` or
        `Direction.CREDIT` -- `post()` checks this with an identity check,
        not `isinstance`, before mutating anything, so an object that merely
        spoofs `isinstance(x, Direction)` (e.g. `unittest.mock.Mock(spec=
        Direction)`) cannot reach here either. The sign mapping below is
        therefore total over `Direction` with no fallback branch: there is
        no third case that could be silently coerced into a credit.

        `amount` must already be identically a `Money` instance whose
        `.cents` is identically an `int` -- `post()` checks
        `type(posting.amount) is Money and type(posting.amount.cents) is
        int`, not `isinstance` on either, before mutating anything, so
        neither a `Money` *subclass* nor a genuine `Money` built from an
        `int` *subclass* `.cents` can reach here. This matters because
        either could otherwise make this method raise mid-loop, after
        earlier postings in the same entry have already been applied: a
        `Money` subclass defining `__radd__` would take reflected-operand
        priority over `Money.__add__` in an expression like `self._balance
        + amount` (`Money` defines no `__radd__` of its own); a `Money`
        subclass overriding `__post_init__` could carry a non-`int`
        `.cents` (e.g. a `float`) straight past every check that only reads
        `.cents`/`.currency`; and a genuine, non-subclassed `Money` whose
        `.cents` is itself an `int` *subclass* (e.g. one overriding
        `__neg__` to raise) would pass `Money.__post_init__`'s
        `isinstance(self.cents, int)` check untouched, then raise from
        exactly the unary `-amount.cents` below. All three are closed at
        the root here by never calling any method on the caller's `amount`
        object, or on its `.cents`, at all: the signed delta is computed
        with the unary `-` applied to a value `post()` has already
        guaranteed is identically `int` (`int.__neg__` cannot be
        overridden by anything of exact type `int`), and the new balance
        is a fresh `Money` built from `int`s this method controls, via
        `Money(self._balance.cents + signed, self._balance.currency)`
        rather than `Money.__add__`. That choice of construction is
        deliberate defence-in-depth against a caller-controlled
        `Money.__radd__`/`__add__`, not a load-bearing guard on its own --
        what actually matters is that the delta added is *signed*, not
        which addition operator computes it. A mutant that reverts this
        line to `self._balance + amount` -- adding the UNSIGNED `amount`
        instead of the signed delta -- is NOT equivalent: every credit
        would then add instead of subtract, and this is KILLED by the
        suite (4 tests fail). The narrower mutant that genuinely is
        equivalent, and does survive the suite BY DESIGN, keeps the signed
        delta but routes it through `Money.__add__` instead of raw `int`
        arithmetic, e.g. `self._balance + Money(signed,
        self._balance.currency)`: given `post()`'s exact-type guarantees on
        `amount.cents` and the fact that both operands already share
        `self._balance.currency`, `Money.__add__` reduces to the same `int`
        addition performed here, so that variant is unreachable-by-
        construction the same way the documented-unreachable `else` branch
        immediately below is.
        """
        if direction is Direction.DEBIT:
            signed = amount.cents
        elif direction is Direction.CREDIT:
            signed = -amount.cents
        else:  # pragma: no cover - unreachable, see docstring above
            raise TypeError(f"direction must be a Direction, got {direction!r}")
        self._balance = Money(self._balance.cents + signed, self._balance.currency)
        self._history.append((direction, amount))


class Ledger:
    """A chart of accounts plus a journal, enforcing double-entry balance."""

    def __init__(self, currency: str = "USD") -> None:
        self._currency = currency
        self._accounts: dict[str, LedgerAccount] = {}

    @property
    def currency(self) -> str:
        return self._currency

    def open_account(self, name: str, kind: AccountKind) -> LedgerAccount:
        """Open a new named account with the given classification.

        Raises:
            ValueError: if `name` is not a non-empty string.
            TypeError: if `kind` is not identically one of `AccountKind`'s
                own members -- this is what makes a typo like
                `open_account("Cash", "asset")` fail loudly here instead of
                silently mis-sorting (or crashing with a bare `KeyError`)
                later, in `trial_balance()`. The check is membership by
                identity (`any(kind is member for member in AccountKind)`),
                not `isinstance(kind, AccountKind)`: `isinstance` admits
                anything whose `__class__` merely claims to be `AccountKind`
                -- for example `unittest.mock.Mock(spec=AccountKind)` --
                which would otherwise reach `self._accounts[name] = ...`
                and then raise a bare `KeyError` out of `trial_balance()`,
                exactly the failure mode this guard exists to prevent.
            DuplicateAccount: if `name` is already open on this ledger.
        """
        if not isinstance(name, str) or not name:
            raise ValueError(f"account name must be a non-empty string, got {name!r}")
        if not any(kind is member for member in AccountKind):
            raise TypeError(f"kind must be an AccountKind, got {kind!r}")
        if name in self._accounts:
            raise DuplicateAccount(f"account already open: {name!r}")
        account = LedgerAccount(name, kind, self.currency)
        self._accounts[name] = account
        return account

    def accounts(self) -> list[LedgerAccount]:
        return list(self._accounts.values())

    def post(self, memo: str, postings: Sequence[Posting]) -> JournalEntry:
        """Post a balanced journal entry.

        Validates the entire entry before mutating anything, in this order:
        at least two postings; every direction identically `Direction.DEBIT`
        or `Direction.CREDIT`; every amount identically a `Money` instance
        (not a subclass) whose `.cents` is identically an `int` (not an
        `int` subclass); every amount strictly positive; every posting's
        `account` identically a `str` (not a subclass); every named account
        already open; every currency matches the currency the target
        account was opened with; total debits equal total credits. Only
        after all eight pass does it apply the postings, so a rejected
        entry leaves every balance and every history byte-identical to
        before the call, and -- because every check that precedes the apply
        loop is exact, not merely duck-typed -- the apply loop itself cannot
        raise for any input that reaches it.

        Raises:
            UnbalancedEntry: fewer than two postings, or debits != credits.
            TypeError: any posting's direction is not identically
                `Direction.DEBIT` or `Direction.CREDIT` -- this is what makes
                a typo like `Posting("Cash", "debit", ...)` fail loudly here
                instead of silently falling out of both the debit and credit
                totals (which would let `0 == 0` pass a journal entry that is
                not actually balanced at all) -- or any posting's amount is
                not identically a `Money` instance, or is a genuine `Money`
                whose `.cents` is not identically an `int` (checked with
                `type(posting.amount) is Money and type(posting.amount.cents)
                is int`, not `isinstance` on either) -- this is what makes a
                duck-typed stand-in (something with a `.cents` and
                `.currency` that isn't actually `Money`), a genuine `Money`
                *subclass* (which `isinstance` would admit), and a genuine,
                non-subclassed `Money` built from an `int` *subclass*
                `.cents` (e.g. one that raises from `__neg__`, which
                `Money.__post_init__`'s own `isinstance(self.cents, int)`
                check admits) all fail loudly here instead of reaching the
                apply loop, where any of the three could otherwise raise
                mid-loop -- a duck-typed stand-in out of
                `Money.__post_init__`, a `Money` subclass by overriding
                `__radd__` or `__post_init__`, an `int`-subclass `.cents` by
                overriding `__neg__` -- after earlier postings in the same
                entry have already been applied -- or any posting's
                `account` is not identically a `str` (checked with
                `type(posting.account) is str`, not `isinstance`) -- this is
                what makes a `str` *subclass* whose `__eq__`/`__hash__` are
                overridden to answer differently on different calls (e.g.
                "found" for this method's own membership/lookup checks, then
                "not found" once the apply loop reaches it) fail loudly here
                instead of clearing every check above and then raising a
                bare `KeyError` out of `self._accounts[posting.account]`
                partway through the apply loop, after earlier postings in
                the same entry have already been applied.
            InvalidAmount: any posting's amount is not strictly positive.
            UnknownAccount: any posting names an account that is not open.
            ValueError: any posting's currency does not match the currency
                the target account was opened with.
        """
        postings = tuple(postings)

        if len(postings) < 2:
            raise UnbalancedEntry("a journal entry needs at least two postings")

        for posting in postings:
            if (
                posting.direction is not Direction.DEBIT
                and posting.direction is not Direction.CREDIT
            ):
                raise TypeError(
                    f"posting to {posting.account!r} requires Direction.DEBIT "
                    f"or Direction.CREDIT, got {posting.direction!r}"
                )

        for posting in postings:
            if type(posting.amount) is not Money or type(posting.amount.cents) is not int:
                raise TypeError(
                    f"posting to {posting.account!r} requires a Money amount, "
                    f"got {posting.amount!r}"
                )

        for posting in postings:
            if posting.amount.cents <= 0:
                raise InvalidAmount(
                    f"posting to {posting.account!r} requires a positive amount, "
                    f"got {posting.amount.cents} {posting.amount.currency}"
                )

        for posting in postings:
            if type(posting.account) is not str:
                raise TypeError(
                    f"posting requires a str account, got {posting.account!r}"
                )

        for posting in postings:
            if posting.account not in self._accounts:
                raise UnknownAccount(posting.account)

        for posting in postings:
            account_currency = self._accounts[posting.account].currency
            if posting.amount.currency != account_currency:
                raise ValueError(
                    f"currency mismatch: posting to {posting.account!r} is "
                    f"{posting.amount.currency}, ledger is {self.currency}"
                )

        total_debits = sum(
            (p.amount.cents for p in postings if p.direction is Direction.DEBIT), 0
        )
        total_credits = sum(
            (p.amount.cents for p in postings if p.direction is Direction.CREDIT), 0
        )
        if total_debits != total_credits:
            raise UnbalancedEntry(
                f"entry does not balance: {total_debits} debits vs {total_credits} credits"
            )

        for posting in postings:
            self._accounts[posting.account]._apply(posting.direction, posting.amount)

        return JournalEntry(memo=memo, postings=postings)

    def trial_balance(self) -> TrialBalance:
        """Return a point-in-time `TrialBalance`, ordered by classification."""
        kind_order = {kind: index for index, kind in enumerate(AccountKind)}
        ordered = sorted(
            self._accounts.values(), key=lambda a: (kind_order[a.kind], a.name)
        )
        rows = tuple(
            TrialBalanceRow(
                account=a.name,
                kind=a.kind.value,
                debit=Money(max(a.balance.cents, 0), a.currency),
                credit=Money(max(-a.balance.cents, 0), a.currency),
            )
            for a in ordered
        )
        return TrialBalance(rows=rows, currency=self.currency)
