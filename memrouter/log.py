"""The local replay log.

Every call that changes memory is appended here as one JSON line. The log is
the source of truth for switching providers: `memrouter migrate` reads it and
replays the surviving adds into the new provider. It stays on your machine.

Record shapes (all share `v`, `op`, `ts`):

    {"v": 1, "op": "add",    "ts": ..., "id": <add_id>, "user_id": ..., "messages": [...],
     "provider": "mem0", "refs": [...], "metadata": {...}}
    {"v": 1, "op": "update", "ts": ..., "id": <add_id>, "messages": [...], "metadata": {...}}
    {"v": 1, "op": "delete", "ts": ..., "id": <add_id>}
    {"v": 1, "op": "reset",  "ts": ..., "user_id": ...}

`id` is MemRouter's own identifier for an add. It is the handle you pass to
`update` and `delete`, and it is stable across providers. `refs` are the
provider's identifiers and only matter on the provider named in the record.
"""

from __future__ import annotations

import json
import os
import time
import uuid
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Iterator

from .types import Message

LOG_VERSION = 1
DEFAULT_LOG_PATH = "./memrouter.log"


def new_id() -> str:
    return uuid.uuid4().hex


@dataclass
class AddRecord:
    """One surviving add after replaying updates and deletes over the log."""

    id: str
    user_id: str
    messages: list[Message]
    metadata: dict[str, Any] = field(default_factory=dict)
    ts: float = 0.0
    provider: str | None = None
    refs: list[str] = field(default_factory=list)


class ReplayLog:
    def __init__(self, path: str | os.PathLike[str] = DEFAULT_LOG_PATH):
        self.path = Path(path)

    # -- writing ----------------------------------------------------------

    def _append(self, record: dict[str, Any]) -> None:
        record = {"v": LOG_VERSION, "ts": time.time(), **record}
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(record, ensure_ascii=False) + "\n")

    def add(
        self,
        add_id: str,
        user_id: str,
        messages: list[Message],
        *,
        provider: str | None = None,
        refs: list[str] | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> None:
        self._append(
            {
                "op": "add",
                "id": add_id,
                "user_id": user_id,
                "messages": list(messages),
                "provider": provider,
                "refs": list(refs or []),
                "metadata": dict(metadata or {}),
            }
        )

    def update(
        self,
        add_id: str,
        messages: list[Message],
        *,
        provider: str | None = None,
        refs: list[str] | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> None:
        self._append(
            {
                "op": "update",
                "id": add_id,
                "messages": list(messages),
                "provider": provider,
                "refs": list(refs or []),
                "metadata": dict(metadata or {}),
            }
        )

    def delete(self, add_id: str) -> None:
        self._append({"op": "delete", "id": add_id})

    def reset(self, user_id: str) -> None:
        self._append({"op": "reset", "user_id": user_id})

    # -- reading ----------------------------------------------------------

    def records(self) -> Iterator[dict[str, Any]]:
        """Every raw record, in order. Blank and corrupt lines are skipped."""
        if not self.path.exists():
            return
        with self.path.open("r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    yield json.loads(line)
                except json.JSONDecodeError:
                    continue

    def surviving_adds(self, user_id: str | None = None) -> list[AddRecord]:
        """Adds that are still live after applying updates, deletes and resets.

        This is what a migrate replays into a new provider. Order is the
        original add order, which matters for providers that reason about
        time.
        """
        live: dict[str, AddRecord] = {}
        for rec in self.records():
            op = rec.get("op")
            if op == "add":
                r = AddRecord(
                    id=rec["id"],
                    user_id=rec["user_id"],
                    messages=rec.get("messages", []),
                    metadata=rec.get("metadata", {}),
                    ts=rec.get("ts", 0.0),
                    provider=rec.get("provider"),
                    refs=rec.get("refs", []),
                )
                live[r.id] = r
            elif op == "update":
                r = live.get(rec["id"])
                if r is not None:
                    r.messages = rec.get("messages", r.messages)
                    r.metadata = rec.get("metadata", r.metadata)
                    if rec.get("provider"):
                        r.provider = rec["provider"]
                        r.refs = rec.get("refs", [])
            elif op == "delete":
                live.pop(rec["id"], None)
            elif op == "reset":
                uid = rec.get("user_id")
                for k in [k for k, v in live.items() if uid is None or v.user_id == uid]:
                    live.pop(k)
        out = list(live.values())
        if user_id is not None:
            out = [r for r in out if r.user_id == user_id]
        return out

    def get(self, add_id: str) -> AddRecord | None:
        for r in self.surviving_adds():
            if r.id == add_id:
                return r
        return None

    def stats(self) -> dict[str, Any]:
        counts: dict[str, int] = {}
        users: set[str] = set()
        for rec in self.records():
            counts[rec.get("op", "?")] = counts.get(rec.get("op", "?"), 0) + 1
            if "user_id" in rec:
                users.add(rec["user_id"])
        live = self.surviving_adds()
        return {
            "path": str(self.path),
            "records": counts,
            "live_adds": len(live),
            "live_messages": sum(len(r.messages) for r in live),
            "users": sorted(users),
        }
