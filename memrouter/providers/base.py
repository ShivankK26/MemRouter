"""The provider interface.

An adapter does four things and nothing else: add messages, search, delete
what an add produced, and wipe a user. No adapter stores anything on
MemRouter's side; all state lives with the provider and in your local log.
"""

from __future__ import annotations

import time
from abc import ABC, abstractmethod
from typing import Any

from ..types import AddResult, Message, SearchHit, SearchResult


class Provider(ABC):
    name: str = "base"

    @abstractmethod
    def add(self, messages: list[Message], *, user_id: str, metadata: dict[str, Any] | None = None) -> AddResult:
        """Store a batch of messages for one user. Returns provider refs."""

    @abstractmethod
    def search(self, query: str, *, user_id: str, limit: int = 10) -> SearchResult:
        """Return up to `limit` memories relevant to `query` for one user."""

    def delete(self, refs: list[str], *, user_id: str) -> None:
        """Delete what an earlier add produced. Default: not supported."""
        raise NotImplementedError(f"{self.name} does not support deleting by ref")

    def reset(self, *, user_id: str) -> None:
        """Delete everything stored for one user. Default: not supported."""
        raise NotImplementedError(f"{self.name} does not support reset")

    # -- helpers for adapters ---------------------------------------------

    @staticmethod
    def _timed() -> float:
        return time.perf_counter()

    @staticmethod
    def _ms(start: float) -> float:
        return round((time.perf_counter() - start) * 1000, 2)

    def _result(self, hits: list[SearchHit], start: float) -> SearchResult:
        return SearchResult(hits=hits, latency_ms=self._ms(start), provider=self.name)

    def _added(self, add_id: str, start: float, refs: list[str] | None = None, raw: Any = None) -> AddResult:
        return AddResult(add_id=add_id, latency_ms=self._ms(start), provider=self.name, refs=list(refs or []), raw=raw)


def env_key(var: str, provider: str) -> str:
    import os

    key = os.environ.get(var)
    if not key:
        raise RuntimeError(
            f"{provider} needs an API key. Set {var} in the environment or pass api_key=... to Memory()."
        )
    return key
