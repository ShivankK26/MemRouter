"""Plain vector-search baseline.

No extraction, no graph, no LLM. Every add is embedded as one chunk per
message and stored in a local JSON file; search is cosine similarity over
that file. This is the floor every real provider should beat.

Embeddings default to OpenAI `text-embedding-3-small` when the `openai`
package and OPENAI_API_KEY are present. Pass `embed=` to use anything else;
tests pass a deterministic local embedder.
"""

from __future__ import annotations

import json
import math
import os
import uuid
from pathlib import Path
from typing import Any, Callable

from ..types import AddResult, Message, SearchHit, SearchResult
from . import register
from .base import Provider

Embedder = Callable[[list[str]], list[list[float]]]


def openai_embedder(model: str = "text-embedding-3-small", api_key: str | None = None) -> Embedder:
    try:
        from openai import OpenAI
    except ImportError:  # pragma: no cover
        raise ImportError("Install the OpenAI SDK for the default embedder: pip install 'memrouter[openai]'") from None
    client = OpenAI(api_key=api_key or os.environ.get("OPENAI_API_KEY"))

    def embed(texts: list[str]) -> list[list[float]]:
        if not texts:
            return []
        out = client.embeddings.create(model=model, input=texts)
        return [d.embedding for d in out.data]

    return embed


def _cosine(a: list[float], b: list[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a)) or 1.0
    nb = math.sqrt(sum(x * x for x in b)) or 1.0
    return dot / (na * nb)


@register("vector")
class VectorProvider(Provider):
    def __init__(self, store_path: str | os.PathLike[str] = "./.memrouter/vector.json", embed: Embedder | None = None, **embed_kwargs: Any):
        self.store_path = Path(store_path)
        self._embed = embed or openai_embedder(**embed_kwargs)
        self._rows: list[dict[str, Any]] = self._load()

    def _load(self) -> list[dict[str, Any]]:
        if self.store_path.exists():
            return json.loads(self.store_path.read_text(encoding="utf-8"))
        return []

    def _save(self) -> None:
        self.store_path.parent.mkdir(parents=True, exist_ok=True)
        self.store_path.write_text(json.dumps(self._rows), encoding="utf-8")

    def add(self, messages: list[Message], *, user_id: str, metadata: dict[str, Any] | None = None) -> AddResult:
        texts = [f"{m.get('name') or m.get('role', 'user')}: {m.get('content', '')}" for m in messages if m.get("content")]
        t = self._timed()
        vectors = self._embed(texts)
        refs = []
        for text, vec in zip(texts, vectors):
            rid = uuid.uuid4().hex
            self._rows.append({"id": rid, "user_id": user_id, "text": text, "vec": vec, "metadata": metadata or {}})
            refs.append(rid)
        self._save()
        return self._added("", t, refs=refs)

    def search(self, query: str, *, user_id: str, limit: int = 10) -> SearchResult:
        t = self._timed()
        qv = self._embed([query])[0]
        scored = [
            (_cosine(qv, r["vec"]), r) for r in self._rows if r["user_id"] == user_id
        ]
        scored.sort(key=lambda s: s[0], reverse=True)
        hits = [SearchHit(text=r["text"], score=round(s, 4), id=r["id"], raw=r) for s, r in scored[:limit]]
        return self._result(hits, t)

    def delete(self, refs: list[str], *, user_id: str) -> None:
        drop = set(refs)
        self._rows = [r for r in self._rows if r["id"] not in drop]
        self._save()

    def reset(self, *, user_id: str) -> None:
        self._rows = [r for r in self._rows if r["user_id"] != user_id]
        self._save()
