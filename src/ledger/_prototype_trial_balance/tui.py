"""PROTOTYPE — throwaway shell. Do not ship this file.

    python -m ledger._prototype_trial_balance.tui

Thin terminal driver over `shapes.py`. Everything interesting is in there.
"""

from __future__ import annotations

import inspect
import sys

from . import shapes
from .book import BROKEN_ENTRY, SAMPLE_ENTRIES, Book

BOLD = "\x1b[1m"
DIM = "\x1b[2m"
RED = "\x1b[31m"
GREEN = "\x1b[32m"
RESET = "\x1b[0m"

LOOKUP_ACCOUNT = "Cash"


class State:
    def __init__(self) -> None:
        self.book = Book()
        self.posted = 0
        self.shape = "1"
        self.show_code = False
        self.message = "Nothing posted yet. Press [j] to post the first entry."

    def post_next(self) -> None:
        if self.posted >= len(SAMPLE_ENTRIES):
            self.message = "No sample entries left. [x] posts a broken one, [r] resets."
            return
        entry = SAMPLE_ENTRIES[self.posted]
        self.book.post(entry)
        self.posted += 1
        self.message = f"Posted: {entry.memo}"

    def post_all(self) -> None:
        while self.posted < len(SAMPLE_ENTRIES):
            self.post_next()
        self.message = f"Posted all {self.posted} sample entries."

    def post_broken(self) -> None:
        self.book.post(BROKEN_ENTRY)
        self.message = f"Posted: {BROKEN_ENTRY.memo}  <-- book no longer balances"


def _source(fn) -> str:
    return inspect.getsource(fn).rstrip()


def render(state: State) -> str:
    spec = shapes.SHAPES[state.shape]
    out: list[str] = []
    out.append(f"{BOLD}PROTOTYPE -- Ledger.trial_balance() return shape{RESET}")
    out.append(
        f"{DIM}throwaway / branch research/trial-balance-shape / verdict is the human's{RESET}"
    )
    out.append("")

    tabs = []
    for key, other in shapes.SHAPES.items():
        label = f" {key}. {other['name']} "
        tabs.append(f"{BOLD}\x1b[7m{label}{RESET}" if key == state.shape else f"{DIM}{label}{RESET}")
    out.append("".join(tabs))
    out.append("")

    out.append(f"{BOLD}Book{RESET} {DIM}(shared by all three shapes){RESET}")
    if not state.book.entries:
        out.append(f"  {DIM}empty{RESET}")
    else:
        for entry in state.book.entries:
            flag = "" if entry.is_balanced else f"  {RED}<- unbalanced entry{RESET}"
            out.append(f"  {DIM}-{RESET} {entry.memo}{flag}")
        out.append(
            f"  {DIM}accounts in posting order: "
            f"{', '.join(state.book.accounts_in_posting_order())}{RESET}"
        )
    out.append("")

    if not state.book.entries:
        out.append(f"{DIM}(post something to see the shapes){RESET}")
    else:
        tb = spec["build"](state.book)
        tasks = spec["tasks"]

        out.append(f"{BOLD}report{RESET}  {DIM}print a trial balance{RESET}")
        out.append(_indent(tasks["report"](tb)))
        out.append("")

        try:
            found = f"{tasks['lookup'](tb, LOOKUP_ACCOUNT)}"
        except KeyError:
            found = "KeyError"
        out.append(
            f"{BOLD}lookup{RESET}  {DIM}balance of {LOOKUP_ACCOUNT}:{RESET} {found}"
        )

        ok = tasks["balanced"](tb)
        colour = GREEN if ok else RED
        out.append(f"{BOLD}balanced{RESET}  {colour}{ok}{RESET}")

        export = tasks["export"](tb)
        out.append(
            f"{BOLD}export{RESET}  {DIM}{len(export.splitlines())} lines of JSON; "
            f"carries account kind: {'kind' in export}{RESET}"
        )
        out.append("")

        if state.show_code:
            out.append(f"{BOLD}What the caller has to write for this shape{RESET}")
            for task in ("report", "lookup", "balanced", "export"):
                out.append(f"{DIM}{_source(tasks[task])}{RESET}")
                out.append("")

    out.append(f"{DIM}{state.message}{RESET}")
    out.append("")
    out.append(
        f"{BOLD}[1/2/3]{RESET}{DIM} shape {RESET}"
        f"{BOLD}[j]{RESET}{DIM} post next {RESET}"
        f"{BOLD}[a]{RESET}{DIM} post all {RESET}"
        f"{BOLD}[x]{RESET}{DIM} post broken entry {RESET}"
        f"{BOLD}[c]{RESET}{DIM} caller code {RESET}"
        f"{BOLD}[r]{RESET}{DIM} reset {RESET}"
        f"{BOLD}[q]{RESET}{DIM} quit{RESET}"
    )
    return "\n".join(out)


def _indent(block: str) -> str:
    return "\n".join("  " + line for line in block.splitlines())


def read_key() -> str:
    """One keystroke on a tty; one line otherwise (so it can be piped)."""
    if not sys.stdin.isatty():
        line = sys.stdin.readline()
        return line.strip()[:1] if line.strip() else ("q" if not line else "\n")
    try:
        import msvcrt  # type: ignore

        return msvcrt.getch().decode("utf-8", "ignore")
    except ImportError:
        import termios
        import tty

        fd = sys.stdin.fileno()
        old = termios.tcgetattr(fd)
        try:
            tty.setraw(fd)
            return sys.stdin.read(1)
        finally:
            termios.tcsetattr(fd, termios.TCSADRAIN, old)


def main() -> None:
    state = State()
    interactive = sys.stdin.isatty()
    while True:
        if interactive:
            print("\033[2J\033[H", end="")
        print(render(state))
        key = read_key()
        if key in ("q", "\x03", ""):
            break
        elif key in shapes.SHAPES:
            state.shape = key
            state.message = f"Shape {key}: {shapes.SHAPES[key]['name']}"
        elif key == "j":
            state.post_next()
        elif key == "a":
            state.post_all()
        elif key == "x":
            state.post_broken()
        elif key == "c":
            state.show_code = not state.show_code
            state.message = "Caller code " + ("shown." if state.show_code else "hidden.")
        elif key == "r":
            state = State()
        if not interactive:
            print()


if __name__ == "__main__":
    main()
