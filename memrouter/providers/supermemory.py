"""Supermemory adapter (`supermemory`).

Not yet run against the live API. Each add becomes one document whose
content is the conversation rendered as "role: content" lines, tagged with
the user_id as its container tag.
"""

from __future__ import annotations

from typing import Any

from ..types import AddResult, Message, SearchHit, SearchResult
from . import register
from .base import Provider, env_key


def render(messages: list[Message]) -> str:
    return "\n".join(f"{m.get('name') or m.get('role', 'user')}: {m.get('content', '')}" for m in messages)


@register("supermemory")
class SupermemoryProvider(Provider):
    def __init__(self, api_key: str | None = None, client: Any = None, **client_kwargs: Any):
        if client is not None:
            self.client = client
            return
        try:
            from supermemory import Supermemory
        except ImportError:  # pragma: no cover
            raise ImportError("Install the Supermemory SDK: pip install 'memrouter[supermemory]'") from None
        self.client = Supermemory(api_key=api_key or env_key("SUPERMEMORY_API_KEY", "Supermemory"), **client_kwargs)

    def add(self, messages: list[Message], *, user_id: str, metadata: dict[str, Any] | None = None) -> AddResult:
        t = self._timed()
        res = self.client.memories.add(content=render(messages), container_tag=user_id, metadata=metadata or None)
        ref = getattr(res, "id", None) or (res.get("id") if isinstance(res, dict) else None)
        return self._added("", t, refs=[str(ref)] if ref else [], raw=res)

    def search(self, query: str, *, user_id: str, limit: int = 10) -> SearchResult:
        t = self._timed()
        res = self.client.search.execute(q=query, container_tag=user_id, limit=limit)
        hits: list[SearchHit] = []
        for r in getattr(res, "results", None) or []:
            chunks = getattr(r, "chunks", None) or []
            text = "\n".join(getattr(c, "content", "") for c in chunks) if chunks else (getattr(r, "summary", None) or getattr(r, "title", "") or "")
            hits.append(SearchHit(text=text, score=getattr(r, "score", None), id=getattr(r, "document_id", None), raw=r))
        return self._result(hits, t)

    def delete(self, refs: list[str], *, user_id: str) -> None:
        for ref in refs:
            self.client.memories.delete(ref)
