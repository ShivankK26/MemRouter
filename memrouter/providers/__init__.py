"""Provider registry. Adapters import their SDK lazily so `memrouter` itself has no dependencies."""

from __future__ import annotations

from typing import Any, Callable

from .base import Provider

_REGISTRY: dict[str, Callable[..., Provider]] = {}


def register(name: str) -> Callable[[type[Provider]], type[Provider]]:
    def deco(cls: type[Provider]) -> type[Provider]:
        _REGISTRY[name] = cls
        cls.name = name
        return cls

    return deco


def available() -> list[str]:
    _load_builtin()
    return sorted(_REGISTRY)


def make(name: str, **kwargs: Any) -> Provider:
    _load_builtin()
    try:
        factory = _REGISTRY[name]
    except KeyError:
        raise ValueError(f"Unknown provider {name!r}. Available: {', '.join(sorted(_REGISTRY))}") from None
    return factory(**kwargs)


def _load_builtin() -> None:
    # Importing the module registers the class. SDKs are imported inside __init__.
    from . import mem0, supermemory, vector, zep  # noqa: F401
