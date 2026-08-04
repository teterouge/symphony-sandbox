# Is the ruflo memory layer reachable from an agent worktree?

- **Status:** ANSWERED — **No.** Zero `mcp__ruflo__*` tools are reachable from this worktree.
- **Date:** 2026-08-04
- **Issue:** [SEI-10](https://linear.app/seidrfoundry/issue/SEI-10/research-is-the-ruflo-memory-layer-reachable-from-an-agent-worktree)
- **Scope:** Findings only. No production code was changed.
- **Measured from:** `Apollo-Seidr:C:/Users/red/dev/symphony-workspaces/SEI-10` @ `5c28f22`

> Everything below was **run**, not assumed. Each claim cites the command that produced it
> and the verbatim response. Where a question could not be answered by experiment, this
> file says so explicitly rather than inferring the answer.

## Answer

1. **Are `mcp__ruflo__*` tools available in this session?** No.
2. **Which ruflo tools are exposed?** None. Not a subset — zero.
3. **Does memory persist across worktrees?** **No**, and for two independent reasons.
   The write path does not exist here (ruflo is registered only for `C:/dev/ah-hcm`), so
   nothing can be written from a worktree at all. And even if it were registered, the
   memory root resolves to `path.resolve(process.cwd(), '.swarm')` with no override set
   anywhere — so every worktree would get its own private, empty database. See
   [Cross-worktree persistence](#cross-worktree-persistence).

**Root cause in one line:** ruflo is registered per-project against `C:/dev/ah-hcm` only,
and its SQLite store is resolved relative to the current working directory — so agent
worktrees get neither the tools nor the data.

## What was run

### Probe 1 — keyword search of the deferred-tool registry

`ruflo` tools, if present, would arrive as deferred MCP tools discoverable via `ToolSearch`.

```
ToolSearch("+ruflo memory_store memory_search")
  -> No matching deferred tools found

ToolSearch("memory store persistent knowledge swarm agent spawn hooks route")
  -> returned only: vercel agent-run tools, SendMessage, EnterWorktree,
     CronDelete, RemoteTrigger, ExitWorktree, Monitor, TaskList, TaskOutput,
     TaskStop, TaskUpdate, WebSearch, buy_credits, get_web_analytics
  -> no mcp__ruflo__* entry
```

The second query deliberately used ruflo's *concepts* (memory, swarm, hooks, spawn) rather
than its name, so a server registered under a different prefix would still have surfaced.
It did not.

### Probe 2 — exact-name lookup

Keyword search can miss on ranking. `select:` does not rank; it resolves exact names.

```
ToolSearch("select:mcp__ruflo__memory_store,mcp__ruflo__memory_search,
            mcp__ruflo__hooks_route,mcp__ruflo__swarm_init,mcp__ruflo__agent_spawn")
  -> No matching deferred tools found
```

All five tool names named in the global `CLAUDE.md` resolve to nothing.

### Probe 3 — control, to prove the instrument works

A negative result is only worth as much as the instrument that produced it. The same
`select:` mechanism was pointed at a tool known to exist:

```
ToolSearch("select:WebFetch")
  -> returned the full WebFetch JSON schema
```

**This is the load-bearing step.** It establishes that `No matching deferred tools found`
means *absent*, not *query malformed*.

### Probe 4 — direct invocation

Registry absence and call-time absence are separable failures, so the tool was called
directly rather than merely looked up:

```
mcp__ruflo__memory_store(key="sei10-main-session-probe",
                        value="written-from-SEI-10-worktree")
  -> Error: No such tool available: mcp__ruflo__memory_store
```

### Probe 5 — subagent runtime (declared ≠ available)

Several agent definitions in this session — `coder`, `researcher`, `tester`,
`system-architect`, `performance-engineer`, and others — **explicitly declare**
`mcp__ruflo__memory_search` and `mcp__ruflo__memory_store` in their tool lists. That makes
the agent definitions look like evidence that ruflo is wired up. They are not.

A `researcher` subagent was spawned as a live probe and asked to enumerate its own runtime
tools and call the ruflo tools it supposedly has:

| Step | Result |
| --- | --- |
| Enumerate own tools | `Read`, `Grep`, `Glob`, `WebSearch`, `WebFetch` — and nothing else |
| Any `mcp__ruflo__*` present? | No |
| Call `mcp__ruflo__memory_store` | `Error: No such tool available: mcp__ruflo__memory_store` |
| Call `mcp__ruflo__memory_search` | `Error: No such tool available: mcp__ruflo__memory_search` |

**The tools named in an agent definition are silently dropped when the backing MCP server
is not connected.** There is no warning, no startup error, and no degraded-mode notice —
the agent simply comes up without them. An agent whose prompt tells it to "store this in
memory" will therefore either fail at the call or, worse, quietly proceed without
persisting anything.

### Probe 6 — the error string distinguishes two different failures

Worth recording as a diagnostic, because the two are easy to conflate:

- Unregistered server: `Error: No such tool available: mcp__ruflo__memory_store`
- Existing-but-gated tool: `Error: No such tool available: ToolSearch. ToolSearch exists
  but is not enabled in this context.`

The ruflo errors carry **no** "exists but is not enabled" qualifier. The failure is
*server never registered*, not *tool filtered out by permissions*. This matters: a
permissions problem would be fixable with a settings change, whereas this needs the server
to actually be attached to the project.

## Cross-worktree persistence

The acceptance criterion asks whether memory written in one worktree is readable from
another. **The intended experiment — write in worktree A, read from worktree B — cannot be
performed, because the write path does not exist** (Probe 4). No `memory_store` call can
succeed from any worktree that is configured like this one.

This is a stronger result than "untested", and it is worth being precise about why:
persistence is not merely unverified, it is *unreachable*. Nothing can round-trip through
a tool that cannot be called.

### Worktree topology

This is the structural reason the question arises at all:

```
git worktree list
C:/Users/red/dev/symphony-workspaces/.program  67d12af [main]
C:/Users/red/dev/symphony-workspaces/SEI-10    5c28f22 [red/sei-10-research-...]
C:/Users/red/dev/symphony-workspaces/SEI-5     5c28f22 [red/sei-5-docstrings-ledger-account]
C:/Users/red/dev/symphony-workspaces/SEI-6     5c28f22 [red/sei-6-add-type-hints-to-account]
C:/Users/red/dev/symphony-workspaces/SEI-9     9035d5d [red/sei-9-add-a-ledger-aggregate-...]
```

Each worktree is a **distinct absolute path**. Claude Code registers MCP servers per
project keyed by absolute path, so a server registered for one path is not inherited by a
sibling — and every new ticket creates a new path. This is the mechanism by which a
per-project ruflo scoped to `C:/dev/ah-hcm` fails to reach anything under
`symphony-workspaces`.

### Why: ruflo is registered for exactly one project, and it is not this one

Read-only inspection of the machine's MCP configuration (no file was modified) found ruflo
registered in exactly one place — `C:\Users\red\.claude.json`, under
`projects` → `C:/dev/ah-hcm` → `mcpServers`:

```json
"ruflo": {
  "type": "stdio",
  "command": "npx",
  "args": ["ruflo@latest", "mcp", "start"],
  "env": {}
}
```

`.claude.json` contains four project keys in total:

| Project key | `mcpServers` |
| --- | --- |
| `C:/dev/ah-hcm` | `["ruflo"]` |
| `C:/dev` | `[]` |
| `C:/dev/hermes-workbench` | `[]` |
| `C:/Users/red/dev/symphony-workspaces/.program` | `[]` |

**There is no entry for `SEI-10`, `SEI-5`, `SEI-6`, or `SEI-9`.** The only
`symphony-workspaces` key is `.program`, whose `mcpServers` is empty. Worktrees are created
per ticket at new absolute paths that no configuration has ever named, so a newly created
worktree can never inherit ruflo.

Checked and confirmed negative:

- `C:\Users\red\.claude\settings.json` — exists, has no `mcpServers`
- `C:\Users\red\.claude\settings.local.json` — does not exist
- `C:\Users\red\.claude\mcp.json` — does not exist
- `.mcp.json` in this worktree — does not exist (the worktree has no `.claude/` at all)
- `.claude.json` root-level `mcpServers` — `null`
- `C:\dev\ah-hcm\.mcp.json` — exists, but registers `claude-flow`, **not** ruflo

The package is also not installed globally: `npm ls -g --depth=0` lists only `vercel`, and
`which ruflo` finds nothing. It resolves purely from the npx cache
(`_npx\2ed56890c96f58f7`, ruflo v3.32.22), which is why `npx ruflo@latest` works in
ah-hcm despite no global install.

### The second, independent barrier: the store is cwd-relative

Even if the tools *were* registered for this worktree, memory still would not be shared.
The registration passes `"env": {}` — no `--project` flag, no db path, no environment
variables — so ruflo falls back entirely to its default path resolution. ruflo is a
branding wrapper over `@claude-flow/cli`; the authoritative resolver is
`@claude-flow/cli/dist/src/memory/memory-initializer.js`:

```js
//   1. CLAUDE_FLOW_MEMORY_PATH env var
//   2. memory.persistPath / memory.path in claude-flow.config.json
//   3. Default: cwd/.swarm
_memoryRootCache = path.resolve(process.cwd(), '.swarm');
```

with `resolveDbPath()` → `path.join(getMemoryRoot(), 'memory.db')`.

Neither override is in play — `CLAUDE_FLOW_MEMORY_PATH` and `CLAUDE_FLOW_DB_PATH` are set
nowhere, and no `claude-flow.config.json` exists. So the memory root is
**`path.resolve(process.cwd(), '.swarm')`** — a function of the current working directory
and nothing else.

The real store, accumulated by runs in ah-hcm:

| File | Size | mtime |
| --- | --- | --- |
| `C:\dev\ah-hcm\.swarm\memory.db` | 10,682,368 B (~10.2 MB) | 2026-08-03 17:49:13 |
| `C:\dev\ah-hcm\.swarm\memory.db-wal` | 325,512 B | 2026-08-03 17:57:43 |

(stat only — no database was opened.) A search across
`C:\Users\red\dev\symphony-workspaces` for `.swarm`, `memory.db*`, `*.sqlite`, `.ruflo`,
and `.claude-flow` returned **zero hits**.

Because the root is cwd-relative, each worktree would get its **own isolated, initially
empty** database at `<worktree>\.swarm\memory.db`, and none of them would see ah-hcm's
~10 MB of accumulated memory. Sharing would require pointing
`CLAUDE_FLOW_MEMORY_PATH` (or `CLAUDE_FLOW_DB_PATH`) at a common absolute location —
currently set nowhere.

> **A trap worth recording.** `C:\dev\ah-hcm\.claude-flow\config.yaml` declares
> `memory: persistPath: .claude-flow/data`, but `getMemoryRoot()` only consults the
> **JSON** config candidates — the YAML `persistPath` is never read. Anyone reading that
> YAML would conclude memory lives somewhere it does not. `cwd/.swarm` wins.

### The two barriers are independent

This matters for anyone trying to fix it, because clearing one barrier alone changes
nothing observable:

1. **Registration.** ruflo is not in this project's `mcpServers`, so the tools do not exist.
2. **Store location.** The store is cwd-relative with no override, so a per-worktree server
   would open a fresh empty database rather than the shared one.

Registering ruflo for a worktree would make the *tools* appear while still giving that
worktree a private, empty memory — which is arguably a worse failure than the current one,
because calls would then **succeed** and silently persist into a database nothing else
reads. The honest fix is both halves: register the server *and* pin
`CLAUDE_FLOW_MEMORY_PATH` to a shared absolute path.

## Consequences

- **`mcp__ruflo__*` cannot be used by any agent working in these worktrees.** Any ticket,
  skill, or agent prompt that depends on ruflo memory will fail or silently no-op.
- **The global `CLAUDE.md` instruction is currently unactionable here.** It tells every
  agent to "use ToolSearch to find and invoke ruflo MCP tools" and names
  `memory_store`, `memory_search`, `hooks_route`, `swarm_init`, `agent_spawn`. In these
  worktrees that instruction cannot be followed. Agents that try will burn turns
  rediscovering this.
- **Agent definitions overstate their capability.** Six-plus agent types advertise ruflo
  tools they do not receive at runtime (Probe 5). The declaration is not a guarantee.
- **Cross-agent memory sharing is not available as a coordination mechanism.** Any design
  that assumes two tickets can hand state to each other through ruflo memory needs a
  different substrate — the repo itself (files, commits, PRs) and the Linear workpad are
  the mechanisms that demonstrably do work across worktrees.
- **There is no partial/degraded mode to fall back to.** It is zero tools, not a reduced
  set, so there is no subset of ruflo functionality worth designing around.

## Verification

`pytest -q` reports **22 passed**, unchanged from `origin/main` @ `5c28f22`. This ticket
adds documentation only and touches no production module, so the suite is a regression
guard rather than a proof of anything claimed above — the claims are proved by the probe
transcripts in [What was run](#what-was-run).
