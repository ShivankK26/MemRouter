"""Shared data types.

Everything a provider sees or returns goes through these, so the adapters
stay thin and the rest of the library never touches a vendor SDK object.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Literal, TypedDict

Role = Literal["user", "assistant", "system"]


class Message(TypedDict, total=False):
    """One chat turn, in the shape most provider SDKs already accept."""

    role: Role
    content: str
    name: str  # optional speaker name, kept because Zep and others use it


@dataclass
class SearchHit:
    """One retrieved memory, normalised across providers.

    `text` is what you would put in a prompt. `score` is whatever the
    provider reports, higher is better, and is not comparable across
    providers. `raw` keeps the provider's own object for anything else.
    """

    text: str
    score: float | None = None
    id: str | None = None
    raw: Any = field(default=None, repr=False)


@dataclass
class SearchResult:
    hits: list[SearchHit]
    latency_ms: float
    provider: str

    @property
    def texts(self) -> list[str]:
        return [h.text for h in self.hits]

    @property
    def context(self) -> str:
        """The hits joined into one block, ready to paste into a prompt."""
        return "\n".join(f"- {h.text}" for h in self.hits)


@dataclass
class AddResult:
    """What came back from a provider's add call.

    `refs` are provider-side identifiers for whatever the provider stored
    (memory ids, message uuids, document ids). They are only meaningful on
    the provider that produced them, so they are kept in the log for
    deletes but never replayed into another provider.
    """

    add_id: str
    latency_ms: float
    provider: str
    refs: list[str] = field(default_factory=list)
    raw: Any = field(default=None, repr=False)
