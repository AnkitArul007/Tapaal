"""Command-line maintenance utilities: ``python -m tapaal.cli prune``."""

import argparse
import asyncio
import logging
import sys
from collections.abc import Sequence

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from tapaal.core.config import get_settings
from tapaal.core.logging import configure_logging
from tapaal.db.session import get_sessionmaker
from tapaal.services.retention import DEFAULT_PRUNE_BATCH_SIZE, prune_expired_events

logger = logging.getLogger(__name__)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="tapaal", description="Tapaal maintenance CLI")
    subparsers = parser.add_subparsers(dest="command", required=True)

    prune_parser = subparsers.add_parser("prune", help="Prune expired webhook events in batches")
    prune_parser.add_argument(
        "--batch-size",
        type=int,
        default=DEFAULT_PRUNE_BATCH_SIZE,
        help=f"Maximum rows deleted per transaction (default: {DEFAULT_PRUNE_BATCH_SIZE})",
    )
    return parser


async def run_prune(
    *,
    batch_size: int = DEFAULT_PRUNE_BATCH_SIZE,
    sessionmaker: async_sessionmaker[AsyncSession] | None = None,
    default_retention_days: int | None = None,
) -> int:
    settings = get_settings()
    active_sessionmaker = sessionmaker or get_sessionmaker()
    retention_days = (
        default_retention_days
        if default_retention_days is not None
        else settings.default_retention_days
    )
    async with active_sessionmaker() as session:
        deleted = await prune_expired_events(
            session,
            default_retention_days=retention_days,
            batch_size=batch_size,
        )
    logger.info("Pruned %d expired events", deleted)
    return deleted


def main(argv: Sequence[str] | None = None) -> int:
    settings = get_settings()
    configure_logging(settings.log_level, settings.log_format)
    args = build_parser().parse_args(argv)

    if args.command == "prune":
        deleted = asyncio.run(run_prune(batch_size=args.batch_size))
        sys.stdout.write(f"Pruned {deleted} expired events\n")
        return 0
    return 1  # pragma: no cover


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
