"""Replay the local log into a provider."""

from __future__ import annotations

import os
import time
from dataclasses import dataclass, field
from typing import Any, Callable

from .log import ReplayLog
from .providers import available, make
from .providers.base import Provider


@dataclass
class MigrateReport:
    provider: str
    adds: int = 0
    messages: int = 0
    users: set[str] = field(default_factory=set)
    failed: list[tuple[str, str]] = field(default_factory=list)
    seconds: float = 0.0

    def summary(self) -> str:
        lines = [
            f"Replayed {self.adds} adds ({self.messages} messages) for {len(self.users)} user(s) into {self.provider} in {self.seconds:.1f}s."
        ]
        if self.failed:
            lines.append(f"{len(self.failed)} add(s) failed:")
            lines += [f"  {aid}: {err}" for aid, err in self.failed]
        return "\n".join(lines)


def migrate(
    to: str | Provider,
    *,
    log_path: str | os.PathLike[str] = "./memrouter.log",
    user_id: str | None = None,
    dry_run: bool = False,
    reset_first: bool = False,
    on_progress: Callable[[int, int], None] | None = None,
    **provider_kwargs: Any,
) -> MigrateReport:
    """Replay every surviving add in the log into `to`.

    The new provider processes the raw messages itself, so what it extracts
    can differ from what the old provider had. You pay the new provider's
    ingestion cost. The log is updated so later deletes know the new refs.
    """
    log = ReplayLog(log_path)
    adds = log.surviving_adds(user_id)
    if dry_run:
        # Count only; do not construct the provider, so no SDK or key is needed.
        name = to.name if isinstance(to, Provider) else to
        if name not in available():
            raise ValueError(f"Unknown provider {name!r}. Available: {', '.join(available())}")
        report = MigrateReport(provider=name)
        report.users = {a.user_id for a in adds}
        report.adds = len(adds)
        report.messages = sum(len(a.messages) for a in adds)
        return report
    provider = to if isinstance(to, Provider) else make(to, **provider_kwargs)
    report = MigrateReport(provider=provider.name)
    report.users = {a.user_id for a in adds}

    start = time.perf_counter()
    if reset_first:
        for uid in sorted(report.users):
            try:
                provider.reset(user_id=uid)
            except NotImplementedError:
                pass
    for i, a in enumerate(adds, 1):
        try:
            res = provider.add(a.messages, user_id=a.user_id, metadata=a.metadata or None)
            log.update(a.id, a.messages, provider=provider.name, refs=res.refs, metadata=a.metadata)
            report.adds += 1
            report.messages += len(a.messages)
        except Exception as e:  # keep going; report at the end
            report.failed.append((a.id, f"{type(e).__name__}: {e}"))
        if on_progress:
            on_progress(i, len(adds))
    report.seconds = time.perf_counter() - start
    return report
