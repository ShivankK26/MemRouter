"""The one class you use."""

from __future__ import annotations

import os
from typing import Any

from .log import DEFAULT_LOG_PATH, ReplayLog, new_id
from .providers import make
from .providers.base import Provider
from .types import AddResult, Message, SearchResult


class Memory:
    """Agent memory behind two calls, with a local log for switching providers.

        mem = Memory(provider="mem0")
        mem.add([{"role": "user", "content": "I'm moving to Lisbon in March."}])
        mem.search("Which city am I moving to?").texts

    Every add, update and delete is also written to `log_path` (default
    ./memrouter.log). That file never leaves your machine. To switch
    providers, run `memrouter migrate --to <provider>`, which replays it.
    """

    def __init__(
        self,
        provider: str | Provider = "vector",
        *,
        user_id: str = "default",
        log_path: str | os.PathLike[str] | None = DEFAULT_LOG_PATH,
        **provider_kwargs: Any,
    ):
        self.provider: Provider = provider if isinstance(provider, Provider) else make(provider, **provider_kwargs)
        self.user_id = user_id
        self.log: ReplayLog | None = ReplayLog(log_path) if log_path else None

    @property
    def provider_name(self) -> str:
        return self.provider.name

    def add(
        self,
        messages: list[Message] | str,
        *,
        user_id: str | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> AddResult:
        """Store messages. A bare string is treated as one user message."""
        if isinstance(messages, str):
            messages = [{"role": "user", "content": messages}]
        uid = user_id or self.user_id
        add_id = new_id()
        res = self.provider.add(list(messages), user_id=uid, metadata=metadata)
        res.add_id = add_id
        if self.log:
            self.log.add(add_id, uid, list(messages), provider=self.provider.name, refs=res.refs, metadata=metadata)
        return res

    def search(self, query: str, *, user_id: str | None = None, limit: int = 10) -> SearchResult:
        return self.provider.search(query, user_id=user_id or self.user_id, limit=limit)

    def update(self, add_id: str, messages: list[Message], *, metadata: dict[str, Any] | None = None) -> AddResult:
        """Replace an earlier add. Implemented as delete then add on the provider."""
        if not self.log:
            raise RuntimeError("update needs a log; construct Memory with log_path set")
        old = self.log.get(add_id)
        if old is None:
            raise KeyError(f"No live add with id {add_id}")
        self._provider_delete(old.refs, old.user_id, old.provider)
        res = self.provider.add(list(messages), user_id=old.user_id, metadata=metadata)
        res.add_id = add_id
        self.log.update(add_id, list(messages), provider=self.provider.name, refs=res.refs, metadata=metadata)
        return res

    def delete(self, add_id: str) -> None:
        """Delete what an earlier add stored, on the provider and in the log."""
        if not self.log:
            raise RuntimeError("delete needs a log; construct Memory with log_path set")
        old = self.log.get(add_id)
        if old is None:
            raise KeyError(f"No live add with id {add_id}")
        self._provider_delete(old.refs, old.user_id, old.provider)
        self.log.delete(add_id)

    def reset(self, *, user_id: str | None = None) -> None:
        """Delete everything for one user, on the provider and in the log."""
        uid = user_id or self.user_id
        self.provider.reset(user_id=uid)
        if self.log:
            self.log.reset(uid)

    def _provider_delete(self, refs: list[str], user_id: str, recorded_provider: str | None) -> None:
        # Refs only mean something on the provider that produced them.
        if not refs or recorded_provider != self.provider.name:
            return
        try:
            self.provider.delete(refs, user_id=user_id)
        except NotImplementedError:
            pass
