"""`memrouter` command line.

    memrouter migrate --to zep [--log ./memrouter.log] [--user alice] [--dry-run] [--reset-first]
    memrouter log stats [--log ./memrouter.log]
    memrouter providers
"""

from __future__ import annotations

import argparse
import json
import sys

from .log import DEFAULT_LOG_PATH, ReplayLog
from .migrate import migrate
from .providers import available


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="memrouter", description="One API for agent memory.")
    sub = p.add_subparsers(dest="cmd", required=True)

    m = sub.add_parser("migrate", help="Replay the local log into another provider.")
    m.add_argument("--to", required=True, help="Target provider: " + ", ".join(available()))
    m.add_argument("--log", default=DEFAULT_LOG_PATH)
    m.add_argument("--user", default=None, help="Only replay this user_id.")
    m.add_argument("--dry-run", action="store_true", help="Count what would be replayed and stop.")
    m.add_argument("--reset-first", action="store_true", help="Wipe each user on the target before replaying.")

    lg = sub.add_parser("log", help="Inspect the local log.")
    lgs = lg.add_subparsers(dest="log_cmd", required=True)
    st = lgs.add_parser("stats")
    st.add_argument("--log", default=DEFAULT_LOG_PATH)

    sub.add_parser("providers", help="List registered providers.")

    args = p.parse_args(argv)

    if args.cmd == "providers":
        print("\n".join(available()))
        return 0

    if args.cmd == "log" and args.log_cmd == "stats":
        print(json.dumps(ReplayLog(args.log).stats(), indent=2))
        return 0

    if args.cmd == "migrate":
        def progress(i: int, n: int) -> None:
            print(f"\r{i}/{n}", end="", file=sys.stderr, flush=True)

        try:
            report = migrate(
                args.to,
                log_path=args.log,
                user_id=args.user,
                dry_run=args.dry_run,
                reset_first=args.reset_first,
                on_progress=None if args.dry_run else progress,
            )
        except (ValueError, RuntimeError, ImportError) as e:
            print(f"migrate failed: {e}", file=sys.stderr)
            return 2
        if not args.dry_run:
            print(file=sys.stderr)
        if args.dry_run:
            print(f"Would replay {report.adds} adds ({report.messages} messages) for {len(report.users)} user(s) into {report.provider}.")
        else:
            print(report.summary())
        return 1 if report.failed else 0

    return 0


if __name__ == "__main__":
    sys.exit(main())
