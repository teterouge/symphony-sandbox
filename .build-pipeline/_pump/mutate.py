"""Correct mutation harness for this repo.

WHY THIS EXISTS: `ledger` is installed EDITABLE. `.venv/Lib/site-packages/
__editable__.ledger-0.1.0.pth` pins the import to the ABSOLUTE worktree path
`C:\\Users\\red\\dev\\symphony-workspaces\\SEI-9\\src\\ledger`. So copying `src/` to a
sandbox and running pytest there silently imports the REAL, UNMUTATED source: the
mutant is never loaded and the suite is always green. Every "SURVIVED" verdict
produced that way is an ARTIFACT, not evidence.

This harness instead mutates the real file IN PLACE, runs the suite, and restores it
via `git checkout --`. The tree is committed, so the restore is total. It refuses to
run unless src/ and tests/ are clean, and it re-verifies cleanliness after every
mutant.
"""
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TARGET = ROOT / "src" / "ledger" / "ledger.py"
PY = ROOT / ".venv" / "Scripts" / "python.exe"


def sh(*args, **kw):
    return subprocess.run(args, cwd=ROOT, capture_output=True, text=True, **kw)


def dirty():
    return sh("git", "status", "--porcelain", "--", "src/", "tests/").stdout.strip()


def restore():
    sh("git", "checkout", "--", "src/", "tests/")


def suite():
    r = subprocess.run([str(PY), "-m", "pytest", "-q"],
                       cwd=ROOT, capture_output=True, text=True)
    lines = [ln for ln in r.stdout.strip().splitlines() if ln.strip()]
    return r.returncode, (lines[-1] if lines else "<no output>")


# Each mutant deletes exactly ONE guard block, by regex on the real source.
MUTANTS = {
    "post(): direction identity guard": re.compile(
        r"\n        for posting in postings:\n"
        r"            if \(\n"
        r"                posting\.direction is not Direction\.DEBIT\n"
        r"(?:.*?\n)*?                \)\n",
        re.S),
    "post(): amount type-is-Money guard": re.compile(
        r"\n        for posting in postings:\n"
        r"            if type\(posting\.amount\) is not Money or "
        r"type\(posting\.amount\.cents\) is not int:\n"
        r"(?:.*?\n)*?                \)\n",
        re.S),
    "post(): positive-amount guard": re.compile(
        r"\n        for posting in postings:\n"
        r"            if posting\.amount\.cents <= 0:\n"
        r"(?:.*?\n)*?                \)\n",
        re.S),
    "post(): account type-is-str guard": re.compile(
        r"\n        for posting in postings:\n"
        r"            if type\(posting\.account\) is not str:\n"
        r"(?:.*?\n)*?                \)\n",
        re.S),
    "post(): unknown-account guard": re.compile(
        r"\n        for posting in postings:\n"
        r"            if posting\.account not in self\._accounts:\n"
        r"                raise UnknownAccount\(posting\.account\)\n",
        re.S),
    "post(): per-account currency guard": re.compile(
        r"\n        for posting in postings:\n"
        r"            account_currency = self\._accounts\[posting\.account\]\.currency\n"
        r"(?:.*?\n)*?                \)\n",
        re.S),
    "post(): len(postings) < 2 guard": re.compile(
        r"\n        if len\(postings\) < 2:\n"
        r"            raise UnbalancedEntry\(.*?\)\n",
        re.S),
    "post(): debits != credits check": re.compile(
        r"\n        if total_debits != total_credits:\n"
        r"            raise UnbalancedEntry\(\n(?:.*?\n)*?            \)\n",
        re.S),
}

# WEAKENING mutants: not deletions, but reverts to the weaker predicate that an
# earlier cycle shipped. Cycle 3 found these were unpinned -- the suite stayed green
# when each was reverted, so the refinement had no test defending it.
WEAKENINGS = {
    "WEAKEN post(): direction identity -> isinstance": (
        "            if (\n"
        "                posting.direction is not Direction.DEBIT\n"
        "                and posting.direction is not Direction.CREDIT\n"
        "            ):\n",
        "            if not isinstance(posting.direction, Direction):\n",
    ),
    "WEAKEN post(): amount type-is -> isinstance": (
        "            if type(posting.amount) is not Money or "
        "type(posting.amount.cents) is not int:\n",
        "            if not isinstance(posting.amount, Money) or "
        "type(posting.amount.cents) is not int:\n",
    ),
    "WEAKEN post(): amount.cents type-is -> isinstance": (
        "            if type(posting.amount) is not Money or "
        "type(posting.amount.cents) is not int:\n",
        "            if type(posting.amount) is not Money or "
        "not isinstance(posting.amount.cents, int):\n",
    ),
    "WEAKEN post(): account type-is -> isinstance": (
        "            if type(posting.account) is not str:\n",
        "            if not isinstance(posting.account, str):\n",
    ),
    "WEAKEN open_account(): kind identity -> isinstance": (
        "        if not any(kind is member for member in AccountKind):\n",
        "        if not isinstance(kind, AccountKind):\n",
    ),
    "WEAKEN open_account(): name type -> truthy only": (
        "        if not isinstance(name, str) or not name:\n",
        "        if not name:\n",
    ),
}

if dirty():
    sys.exit(f"REFUSING TO RUN: src/ or tests/ is dirty:\n{dirty()}")

original = TARGET.read_text(encoding="utf-8")
code, line = suite()
print(f"baseline: {line}  exit={code}")
if code != 0:
    sys.exit("baseline is not green; aborting")

print()
print(f"{'mutant':<48} {'verdict':<22} suite")
print("-" * 92)

survivors = []
try:
    for name, pattern in MUTANTS.items():
        mutant, n = pattern.subn("\n", original, count=1)
        if n == 0:
            print(f"{name:<48} {'PATTERN NOT FOUND':<22} (harness bug -- investigate)")
            survivors.append(name + " [pattern not found]")
            continue
        TARGET.write_text(mutant, encoding="utf-8")
        code, line = suite()
        verdict = "KILLED (real)" if code != 0 else "SURVIVED -- THEATER"
        if code == 0:
            survivors.append(name)
        print(f"{name:<48} {verdict:<22} {line}")
        restore()
        assert not dirty(), f"restore failed after {name}"

    for name, (old, new) in WEAKENINGS.items():
        if old not in original:
            print(f"{name:<48} {'TEXT NOT FOUND':<22} (harness bug -- investigate)")
            survivors.append(name + " [text not found]")
            continue
        TARGET.write_text(original.replace(old, new, 1), encoding="utf-8")
        code, line = suite()
        verdict = "KILLED (pinned)" if code != 0 else "SURVIVED -- UNPINNED"
        if code == 0:
            survivors.append(name)
        print(f"{name:<48} {verdict:<22} {line}")
        restore()
        assert not dirty(), f"restore failed after {name}"
finally:
    restore()

print()
assert TARGET.read_text(encoding="utf-8") == original, "FILE NOT RESTORED"
print("file restored byte-identical:", TARGET.read_text(encoding="utf-8") == original)
print("worktree clean:", not dirty())
code, line = suite()
print(f"post-run suite: {line}  exit={code}")
print()
print("SURVIVORS (guards with no test that dies when they die):",
      survivors if survivors else "NONE -- every guard is covered")
