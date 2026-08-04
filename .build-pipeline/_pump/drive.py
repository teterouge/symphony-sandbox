"""Pump driver for the build-pipeline-orchestrator FSM.

The engine's Transport seam is SYNCHRONOUS (`Transport.run(req) -> AgentResult`,
skill_dispatch.py:544). A Claude Code session cannot spawn a subagent from inside a
blocking Python call, so this driver interleaves the two by memoising replies:

  * every dispatch is keyed `NNN-<skill_key>` in `_pump/cache/`
  * a cache HIT returns the recorded reply immediately (cheap replay)
  * a cache MISS writes `_pump/pending.json` and raises `PumpHalt`, unwinding the FSM

The host agent then answers the pending request with a REAL subagent, writes the reply
into the cache, and re-runs this driver. Replay is deterministic because the FSM's path
depends only on the replies, which are all cached.

Exit codes:  0 = FSM finished/halted (see stdout)   42 = needs a subagent   1 = error
"""
import hashlib
import json
import os
import sys
import traceback
from pathlib import Path

# The engine writes status glyphs (checkmarks, warning signs) into status/latest.md and to
# stdout. On Windows the default cp1252 codec cannot encode them, which kills the run
# mid-state. Force UTF-8 everywhere before importing the engine.
os.environ.setdefault("PYTHONUTF8", "1")
os.environ.setdefault("PYTHONIOENCODING", "utf-8")
for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass

SKILL = Path(os.path.expanduser("~/.claude/skills/build-pipeline-orchestrator/scripts"))
sys.path.insert(0, str(SKILL))

TARGET = Path(__file__).resolve().parents[2]
PUMP = TARGET / ".build-pipeline" / "_pump"
CACHE = PUMP / "cache"
CACHE.mkdir(parents=True, exist_ok=True)

import policy_loader as pl          # noqa: E402
import pipeline_orchestrator as po  # noqa: E402
import skill_dispatch as sd         # noqa: E402


class PumpHalt(Exception):
    """Raised to unwind the FSM when a dispatch has no cached reply yet."""
    def __init__(self, key, req):
        super().__init__(key)
        self.key = key
        self.req = req


_seq = {"n": 0}
_log = []


def transport_fn(req: dict):
    """CallableTransport contract: fn(request_dict) -> AgentResult | dict | str."""
    n = _seq["n"]
    _seq["n"] = n + 1
    skill_key = req.get("skill_key", "?")
    key = f"{n:03d}-{skill_key}"
    path = CACHE / f"{key}.json"

    if path.exists():
        rec = json.loads(path.read_text(encoding="utf-8"))
        # Divergence guard: a replay must hit the same skill in the same order.
        if rec.get("skill_key") != skill_key:
            raise SystemExit(
                f"PUMP DIVERGENCE at seq {n}: cached '{rec.get('skill_key')}' "
                f"but FSM asked for '{skill_key}'. Cache is stale - clear it."
            )
        _log.append(f"  [replay] {key}")
        return rec["reply"]

    # Cache miss -> park the request for the host agent and unwind.
    payload = {
        "key": key,
        "seq": n,
        "skill_key": skill_key,
        "skill": req.get("skill"),
        "subagent_type": req.get("subagent_type"),
        "model": req.get("model"),
        "kind": req.get("kind"),
        "expects": req.get("expects"),
        "codex": req.get("codex"),
        "terminal": req.get("terminal"),
        "cycle": req.get("cycle"),
        "is_fix": req.get("is_fix"),
        "role": req.get("role"),
        "assurance": req.get("assurance"),
        "context": req.get("context"),
        "prompt": req.get("prompt"),
        "request_sha": hashlib.sha256(
            json.dumps(req, sort_keys=True, default=str).encode()
        ).hexdigest()[:16],
    }
    (PUMP / "pending.json").write_text(
        json.dumps(payload, indent=2, default=str), encoding="utf-8"
    )
    raise PumpHalt(key, payload)


def main():
    policy = pl.Policy.resolve(target_dir=TARGET)
    runner = sd.AgentSkillRunner(sd.CallableTransport(transport_fn))

    # Enter at the phase: the product level (charter/PRD/program-decisions/phase-split)
    # is not in scope for a single ticket in an existing repo.
    entry = po.EntryTarget(phase="ledger-core")
    existing = po.ExistingState(product_locked=True, phases=["ledger-core"])

    head = os.popen("git rev-parse --short HEAD").read().strip()
    branch = os.popen("git rev-parse --abbrev-ref HEAD").read().strip()

    try:
        res = po.run_pipeline(
            po.Store(), runner, po.Trace(),
            planning_docs_present=True,
            policy=policy,
            entry_target=entry,
            existing=existing,
            target_dir=str(TARGET),
            head=head, branch=branch,
            repo_class="brownfield-clean",
        )
    except PumpHalt as h:
        print("\n".join(_log))
        print(f"PUMP_PENDING {h.key}")
        print(f"  skill={h.req['skill']}  subagent={h.req['subagent_type']}  "
              f"model={h.req['model']}  expects={h.req['expects']}  "
              f"cycle={h.req.get('cycle')}")
        return 42
    except Exception:
        traceback.print_exc()
        return 1

    print("\n".join(_log))
    print(f"PUMP_DONE done={res.done} halt_state={res.halt_state!r} "
          f"halt_kind={res.halt_kind!r} reason={res.reason!r}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
