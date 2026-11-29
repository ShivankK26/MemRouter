# MemRouter

One API for agent memory. One scoreboard nobody owns.

MemRouter is an open-source Python library that puts agent-memory providers behind the same two calls, `add` and `search`, and a public scoreboard (coming) that tests them all the same way: same conversations, same answer model, same judge, same retrieval budget, your own keys.

MemRouter is not affiliated with any memory provider.

## Status

Pre-alpha. The library skeleton, the local replay log and the migrate command are in place and tested against the local vector baseline. The Mem0, Zep and Supermemory adapters are written to their SDKs' documented shapes but have not yet been run against the live APIs. The benchmark harness and scoreboard are not started. See [docs/PLAN.md](docs/PLAN.md) for the full plan.

## Install

```
pip install memrouter            # library only, no provider SDKs
pip install 'memrouter[mem0]'    # or [zep], [supermemory], [openai], [all]
```

Requires Python 3.10 or newer.

## Use

```python
from memrouter import Memory

mem = Memory(provider="mem0")            # reads MEM0_API_KEY from the environment
mem.add([
    {"role": "user", "content": "I'm moving to Lisbon in March."},
    {"role": "assistant", "content": "Nice. Lisbon in spring is lovely."},
])

res = mem.search("Which city did I say I was moving to?")
res.texts        # ["User is moving to Lisbon in March", ...]
res.latency_ms   # 212.4
res.context      # the hits as a bulleted block, ready for a prompt
```

Providers: `mem0`, `zep`, `supermemory`, and `vector`, a plain embedding search over a local file that acts as the floor every real provider should beat. `vector` uses OpenAI embeddings by default; pass `embed=` for anything else.

```python
Memory(provider="zep", api_key="...")
Memory(provider="vector", store_path="./.memrouter/vector.json")
Memory(provider="supermemory", user_id="alice")
```

## Switching providers

Every `add`, `update`, `delete` and `reset` is appended to a local log, `./memrouter.log` by default, in one standard format. The log stays on your machine. MemRouter never sees it.

```
memrouter migrate --to zep
```

This replays every surviving add from the log into Zep, which builds its own memory from the raw messages. Three things to know:

- You pay the new provider's ingestion cost.
- Results can differ after a switch, because each provider extracts different things from the same conversation.
- Deletes and edits go through `Memory.delete` and `Memory.update` so they are recorded in the log. Anything deleted directly in a provider's dashboard will come back on the next migrate.

Other commands:

```
memrouter migrate --to zep --dry-run      # count what would be replayed
memrouter migrate --to zep --user alice   # one user only
memrouter migrate --to zep --reset-first  # wipe the target first
memrouter log stats
memrouter providers
```

## Log format

One JSON object per line. `id` is MemRouter's handle for an add and is stable across providers. `refs` are the provider's own ids and only mean something on the provider named in the record.

```json
{"v": 1, "ts": 1764412800.1, "op": "add", "id": "9f1c...", "user_id": "alice", "messages": [{"role": "user", "content": "..."}], "provider": "mem0", "refs": ["mem_123"], "metadata": {}}
{"v": 1, "ts": 1764412900.4, "op": "update", "id": "9f1c...", "messages": [...], "provider": "mem0", "refs": ["mem_124"], "metadata": {}}
{"v": 1, "ts": 1764413000.9, "op": "delete", "id": "9f1c..."}
{"v": 1, "ts": 1764413100.2, "op": "reset", "user_id": "alice"}
```

## Adding a provider

Subclass `memrouter.Provider`, implement `add` and `search` (and `delete` and `reset` if the provider supports them), and register it:

```python
from memrouter.providers import register
from memrouter.providers.base import Provider

@register("myprovider")
class MyProvider(Provider):
    ...
```

Adapters import their SDK inside `__init__`, so the base package has no dependencies.

## Out of scope

- Storing your data. The log is yours.
- Routing or failover between providers at run time. Memory is stateful, so you cannot fail over to a provider that never saw the data.
- Translating one provider's extracted memories into another's format. Replay from raw messages instead.

## Development

```
uv venv -p 3.13 .venv
uv pip install -p .venv/bin/python -e '.[dev]'
.venv/bin/python -m pytest
```

## Licence

MIT. See [LICENSE](LICENSE).
