"""Zep Cloud adapter (`zep-cloud`).

Not yet run against the live API. Zep organises memory as users, threads
and a per-user graph. We create the user and one thread per user_id on
first use, add messages to that thread, and search the user's graph.
"""

from __future__ import annotations

from typing import Any

from ..types import AddResult, Message, SearchHit, SearchResult
from . import register
from .base import Provider, env_key


@register("zep")
class ZepProvider(Provider):
    def __init__(
        self,
        api_key: str | None = None,
        client: Any = None,
        thread_prefix: str = "memrouter-",
        search_scope: str = "edges",
        **client_kwargs: Any,
    ):
        self.thread_prefix = thread_prefix
        self.search_scope = search_scope
        self._ready: set[str] = set()
        if client is not None:
            self.client = client
            return
        try:
            from zep_cloud.client import Zep
        except ImportError:  # pragma: no cover
            raise ImportError("Install the Zep SDK: pip install 'memrouter[zep]'") from None
        self.client = Zep(api_key=api_key or env_key("ZEP_API_KEY", "Zep"), **client_kwargs)

    def _thread_id(self, user_id: str) -> str:
        return f"{self.thread_prefix}{user_id}"

    def _ensure(self, user_id: str) -> str:
        tid = self._thread_id(user_id)
        if user_id in self._ready:
            return tid
        for call in (
            lambda: self.client.user.add(user_id=user_id),
            lambda: self.client.thread.create(thread_id=tid, user_id=user_id),
        ):
            try:
                call()
            except Exception as e:  # already exists is fine
                if "exist" not in str(e).lower() and "409" not in str(e):
                    raise
        self._ready.add(user_id)
        return tid

    def add(self, messages: list[Message], *, user_id: str, metadata: dict[str, Any] | None = None) -> AddResult:
        from zep_cloud.types import Message as ZepMessage

        tid = self._ensure(user_id)
        zmsgs = [
            ZepMessage(role=m.get("role", "user"), content=m.get("content", ""), name=m.get("name"))
            for m in messages
        ]
        t = self._timed()
        res = self.client.thread.add_messages(thread_id=tid, messages=zmsgs)
        refs = list(getattr(res, "message_uuids", None) or [])
        return self._added("", t, refs=[str(r) for r in refs], raw=res)

    def search(self, query: str, *, user_id: str, limit: int = 10) -> SearchResult:
        t = self._timed()
        res = self.client.graph.search(user_id=user_id, query=query, scope=self.search_scope, limit=limit)
        hits: list[SearchHit] = []
        for e in getattr(res, "edges", None) or []:
            hits.append(SearchHit(text=getattr(e, "fact", "") or "", score=getattr(e, "score", None), id=getattr(e, "uuid_", None), raw=e))
        for n in getattr(res, "nodes", None) or []:
            text = getattr(n, "summary", None) or getattr(n, "name", "") or ""
            hits.append(SearchHit(text=text, score=getattr(n, "score", None), id=getattr(n, "uuid_", None), raw=n))
        return self._result(hits, t)

    def reset(self, *, user_id: str) -> None:
        try:
            self.client.user.delete(user_id=user_id)
        finally:
            self._ready.discard(user_id)
