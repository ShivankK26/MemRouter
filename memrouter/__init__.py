"""MemRouter: one API for agent memory, and a local log so you can switch providers."""

from .log import ReplayLog
from .memory import Memory
from .migrate import migrate
from .providers import available as available_providers
from .providers.base import Provider
from .types import AddResult, Message, SearchHit, SearchResult

__version__ = "0.0.1"
__all__ = [
    "Memory",
    "Provider",
    "ReplayLog",
    "migrate",
    "available_providers",
    "AddResult",
    "Message",
    "SearchHit",
    "SearchResult",
]
