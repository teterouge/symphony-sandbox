"""Extract a subagent's final artifact text from its transcript, byte-faithfully.

Content-expecting FSM states want the artifact BODY as the transport reply. Rather than
re-emitting a long document through the host agent's context (expensive and lossy), pull it
straight out of the subagent's own transcript JSONL.

Usage:  python grab.py <agentId> [startswith-marker] [-> writes out.md]
"""
import json
import pathlib
import sys

PUMP = pathlib.Path(__file__).resolve().parent
TASKS = pathlib.Path(
    r"C:\Users\red\AppData\Local\Temp\claude"
    r"\C--Users-red-dev-symphony-workspaces-SEI-9"
    r"\806f7ba0-8e41-4c26-9c30-95f76d5e1653\tasks"
)

agent_id = sys.argv[1]
marker = sys.argv[2] if len(sys.argv) > 2 else None

path = TASKS / f"{agent_id}.output"
texts = []
for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
    try:
        d = json.loads(line)
    except Exception:
        continue
    if d.get("type") != "assistant":
        continue
    for c in d.get("message", {}).get("content", []):
        if c.get("type") == "text" and c.get("text", "").strip():
            texts.append(c["text"])

if not texts:
    sys.exit("no assistant text blocks found")

cand = [t for t in texts if t.lstrip().startswith(marker)] if marker else texts
if not cand:
    sys.exit(f"no block starting with {marker!r}; "
             f"first 200 chars of longest: {max(texts, key=len)[:200]!r}")

doc = max(cand, key=len)
(PUMP / "out.md").write_text(doc, encoding="utf-8")
print(f"wrote out.md chars={len(doc)} lines={doc.count(chr(10)) + 1}")
