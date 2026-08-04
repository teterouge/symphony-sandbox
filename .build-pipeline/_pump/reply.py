"""Record a subagent's reply into the pump cache, then the driver can replay it.

Usage:  python reply.py <key> <reply.json|->
The reply file holds either an audit dict ({"verdict":..,"blockers":..}) or, for
content-expecting skills, {"content": "..."} / a bare string.
"""
import json
import sys
from pathlib import Path

PUMP = Path(__file__).resolve().parent
CACHE = PUMP / "cache"
CACHE.mkdir(parents=True, exist_ok=True)

key = sys.argv[1]
raw = sys.stdin.read() if sys.argv[2] == "-" else Path(sys.argv[2]).read_text(encoding="utf-8")

try:
    reply = json.loads(raw)
except json.JSONDecodeError:
    reply = raw  # plain text body for content skills

pending = json.loads((PUMP / "pending.json").read_text(encoding="utf-8"))
assert pending["key"] == key, f"pending is {pending['key']}, not {key}"

(CACHE / f"{key}.json").write_text(
    json.dumps({"skill_key": pending["skill_key"], "key": key,
                "request_sha": pending["request_sha"], "reply": reply},
               indent=2),
    encoding="utf-8",
)
print(f"cached {key}")
