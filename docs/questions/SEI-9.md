# SEI-9 — Open questions

Status: CLOSED -- Q1 and Q2 settled by the owner 2026-08-04. Q3 was deliberately left
open with delegated authority and is now answered below on my recommendation. All three
dispositions are durable as receipts in `.build-pipeline/receipts/assumptions.jsonl`
(`sei9-accept-terminal-gate`, `sei9-warning1-deferred`,
`sei9-invalidamount-export-override`). Q2's fix is filed as SEI-14. No open questions
remain on this ticket.
<!-- TO ANSWER: type under any of the Answer headings below, then move this
     issue to In Progress in Linear. That move is the only signal needed - you
     do not have to edit this line. Partial answers are fine: the agent acts on
     what you answered and re-parks for the rest.
     (This note deliberately avoids the literal answer marker, so that anything
     parsing this file does not match these instructions as a reply.) -->

The governed build-pipeline FSM ran to completion and **halted at `BUILD_AUDIT` with
`halt_kind=escalate`**. Its own words, from `.build-pipeline/status/latest.json`:

> `PING: 0b/1w after 5 cycles -- glance and decide keep-going or stop`

That halt is why this file exists. Everything below is a decision I am not authorised to
take alone.

**Where the code stands right now:** 61 tests pass; all four acceptance criteria are
verified met; `Account` and `Money` are byte-identical to base `5c28f22`; all 14 mutation
probes are killed with zero survivors. **Zero blockers.** One warning remains.

---

## 1. Accept SEI-9 now at 0 blockers / 1 warning, or authorise more audit cycles?

**Unblocks:** SEI-9 itself (merge or keep grinding). Also sets the precedent for how every
future `pipeline:build` ticket terminates when it converges but never reaches perfectly
clean.

**Facts established:** The policy's `build_audit` cap is 5. Six audit cycles ran. The
finding trajectory was strictly converging, and every cycle's findings were genuinely
closed and mutation-pinned, with no repeated-blocker thrash:

| cycle | result | what it found |
|---|---|---|
| 1 | 1 blocker | `post()` never type-checked `Posting.direction`; a string direction fell into *neither* debit nor credit total, so `0 == 0` "balanced", while `_apply` silently treated it as a credit → ledger permanently unbalanced |
| 2 | 1 blocker | same class, sibling field: `Posting.amount` unenforced → duck-typed amount detonated *inside* the apply loop, leaving partial state |
| 3 | 0b / 5w | fixes were real but incomplete across siblings; three fixes had no test pinning them |
| 4 | 0b / 3w | `type(amount) is Money` still admitted `int` **subclasses** as `cents` |
| 5 | 0b / 3w | a docstring asserted a mutation verdict that was factually false |
| 6 | 0b / 1w | the residual in Q2 below |

Two of these were real defects that a normal review would very plausibly have shipped —
both produced a **permanently unbalanced ledger**, which is precisely what this ticket
exists to prevent.

**Options**
- (a) **Accept now.** Merge at 0 blockers; file the Q2 residual as a follow-up ticket.
- (b) **Authorise 1–2 more cycles** to reach a perfectly clean gate.
- (c) **Accept, but require the Q2 fix before merge** as a single bounded change.

**Recommendation:** (c) — the residual is a false sentence in a docstring, not a defect;
correcting it is a few lines with zero behavioural risk, and it removes the one remaining
untrue claim in the module. Failing that, (a): six cycles on ~350 lines is well past
diminishing returns, and the cap fired exactly as designed.

**Answer:**
<!-- write below this line -->
(a) Accept now. Merge at 0 blockers; the Q2 residual is filed as a follow-on ticket.
Six cycles on ~350 lines is past diminishing returns and the cap fired as designed.
This is the precedent: a converging pipeline:build ticket that reaches 0 blockers
ships, with residual warnings filed as follow-on work rather than held at the gate.


---

## 2. The residual warning: enforce `Posting` as a type, or narrow the claim?

**Unblocks:** Q1(c), and the wording of the invariant that later ledger work builds on.

**Facts established:** `post()` now type-enforces every *field* of `Posting`
(`account`/`direction`/`amount`), but never checks that each element **is** a `Posting`.
It re-reads those three attributes across eight validation passes and again in the apply
loop. A non-`Posting` object exposing them as **properties whose value changes between
reads** clears all eight checks and then breaks the apply loop, leaving partial state —
verified, three separate ways, one of which raises from the branch marked
`# pragma: no cover - unreachable`.

This needs a caller to hand `post()` a stateful fake. Real `Posting` objects are frozen
dataclasses, so no plausible caller hits it. What is unambiguously false is the *claim*:
`post()` and `_apply` both state the apply loop "cannot raise for any input", and spec I3
says "provably non-raising apply loop".

**Options**
- (a) **Narrow the claim.** Scope the docstrings and the `pragma` to genuine `Posting`
  instances. No behaviour change, no new rejection, prose becomes true.
- (b) **Enforce `type(posting) is Posting`.** Makes the existing claim literally true, but
  is a real behaviour change: it rejects duck-typed and subclassed postings that work
  fine today.
- (c) **Bind each attribute once into locals** at the top of `post()`. Makes the claim
  true *and* keeps duck-typing working — but is the largest change of the three.

**Recommendation:** (a) — the module's stated threat model is protecting the *ledger's*
invariants from ordinary caller mistakes, not defending against a hostile stateful fake.
(b) would break legitimate duck-typing to close a hole nobody can reach by accident. If
you want the stronger guarantee rather than the honest weaker sentence, (c) is the one to
pick.

**Answer:**
<!-- write below this line -->
(a) Narrow the claim. Scope the docstrings and the pragma to genuine Posting
instances -- no behaviour change. This is the follow-on ticket's work, not a
pre-merge blocker.


---

## 3. `InvalidAmount` is now exported, which contradicts the locked spec. Keep it?

**Unblocks:** the public surface of `ledger/__init__.py`, and the precedent for whether an
auditor-directed fix may override a locked spec exclusion.

**Facts established:** `Ledger.post()` documents that it raises `InvalidAmount`, but the
package did not export it — so a consumer of the declared public surface could not catch
an exception the public method documents, while `UnbalancedEntry`, `UnknownAccount` and
`DuplicateAccount` all *were* exported. A cycle-2 auditor flagged that asymmetry and I
exported it.

The locked spec, **§7 item 14**, explicitly lists re-exporting `InvalidAmount` as *out of
scope*. So an auditor-directed fix overrode a locked exclusion. I am flagging that rather
than quietly keeping it. (`InsufficientFunds` remains unexported; it is `Account`'s, and
`Account` is AC4-frozen.)

**Options**
- (a) **Keep the export.** Additive, non-breaking, fixes a real usability defect.
- (b) **Revert it.** Conform strictly to the locked spec; file the gap separately.

**Recommendation:** (a) — it is additive, it makes a documented exception catchable, and
the spec item reads as "not in scope for this build" rather than a prohibition. But the
governance point stands on its own: **an auditor directive silently outranked a locked
artifact**, and if that is not the precedent you want, say so and I will revert.

**Answer:**
<!-- write below this line -->
*Left open by the owner, with explicit delegation in the Status line above: "Q3
deliberately left open; take your recommendation and record it." Proceeding on my
recommendation under that delegated authority, and recording it here.*

**(a) Keep the export.** It is additive and non-breaking, and it makes an exception
that `Ledger.post()` publicly documents actually catchable by a consumer of the
declared public surface. Reverting it would restore a real usability defect to
close a paperwork gap.

The governance point is recorded rather than buried, because it is the part that
outlives this ticket: **an auditor directive silently outranked a locked artifact.**
Locked spec §7 item 14 listed re-exporting `InvalidAmount` as out of scope, and a
cycle-2 auditor finding overrode it without anything stopping to notice. Keeping the
export is the right call on the merits; the precedent — that a mid-build auditor can
edit the locked public surface without a gate — is not one I would want set silently.
It is durable as receipt `sei9-invalidamount-export-override` in
`.build-pipeline/receipts/assumptions.jsonl`.

If that precedent is unwanted, the revert is one line in `src/ledger/__init__.py`
plus the `__all__` entry, and `InsufficientFunds` already shows the alternative
shape (unexported, because it is `Account`'s and `Account` is AC4-frozen).


---

## Not a question — one durable lesson worth keeping

`ledger` is installed **editable**; `.venv/Lib/site-packages/__editable__.ledger-0.1.0.pth`
pins imports to the absolute worktree path. So the obvious way to mutation-test — copy
`src/` to a sandbox, mutate the copy, run pytest there — **silently imports the real,
unmutated source**. The mutant never loads, the suite is always green, and every
"SURVIVED" verdict it produces is an artifact.

That trap produced false results in this ticket before it was caught, including in one of
my own probes. The corrected in-place harness is committed at
`.build-pipeline/_pump/mutate.py`. A second, subtler trap found alongside it: CPython
validates `.pyc` on `(mtime_seconds, size)`, so a same-byte-size in-place edit within one
second reuses stale bytecode and fakes a SURVIVED — run `python -B`.

Worth knowing before anyone trusts a mutation score in this repo again.
