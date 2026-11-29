"""Mem0 adapter (hosted platform via `mem0ai`).

Not yet run against the live API. Shapes follow the mem0ai client as of
late 2026; `search` tolerates both the list and the {"results": [...]}
response forms.
"""

from __future__ import annotations

from typing import Any

from ..types import AddResult, Message, SearchHit, SearchResult
from . import register
from .base import Provider, env_key


@register("mem0")
class Mem0Provider(Provider):
    def __init__(self, api_key: str | None = None, client: Any = None, **client_kwargs: Any):
        if client is not None:
            self.client = client
            return
        try:
            from mem0 import MemoryClient
        except ImportError:  # pragma: no cover
            raise ImportError("Install the Mem0 SDK: pip install 'memrouter[mem0]'") from None
        self.client = MemoryClient(api_key=api_key or env_key("MEM0_API_KEY", "Mem0"), **client_kwargs)

    def add(self, messages: list[Message], *, user_id: str, metadata: dict[str, Any] | None = None) -> AddResult:
        t = self._timed()
        res = self.client.add(list(messages), user_id=user_id, metadata=metadata or None)
        items = res.get("results", res) if isinstance(res, dict) else res
        refs = [str(i["id"]) for i in (items or []) if isinstance(i, dict) and i.get("id")]
        return self._added("", t, refs=refs, raw=res)

    def search(self, query: str, *, user_id: str, limit: int = 10) -> SearchResult:
        t = self._timed()
        res = self.client.search(query, user_id=user_id, limit=limit)
        items = res.get("results", res) if isinstance(res, dict) else res
        hits = [
            SearchHit(text=i.get("memory", ""), score=i.get("score"), id=str(i.get("id") or "") or None, raw=i)
            for i in (items or [])
            if isinstance(i, dict)
        ]
        return self._result(hits, t)

    def delete(self, refs: list[str], *, user_id: str) -> None:
        for ref in refs:
            self.client.delete(ref)

    def reset(self, *, user_id: str) -> None:
        self.client.delete_all(user_id=user_id)
