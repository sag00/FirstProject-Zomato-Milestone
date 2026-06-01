"""CLI for data ingestion: python -m src.ingestion.cli ingest"""

from __future__ import annotations

import argparse
import json
import logging
import sys

from src.config import get_settings
from src.infrastructure.logging_config import setup_logging
from src.ingestion.pipeline import IngestionPipeline


def configure_logging(verbose: bool = False) -> None:
    settings = get_settings()
    level = "DEBUG" if verbose else settings.log_level
    setup_logging(level=level)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Zomato restaurant data ingestion")
    subparsers = parser.add_subparsers(dest="command", required=True)

    ingest_parser = subparsers.add_parser("ingest", help="Load HF dataset and write parquet")
    ingest_parser.add_argument(
        "--force",
        action="store_true",
        help="Re-download and overwrite cached parquet",
    )
    ingest_parser.add_argument(
        "--verbose",
        action="store_true",
        help="Enable debug logging",
    )

    health_parser = subparsers.add_parser("health", help="Check restaurant store status")
    health_parser.add_argument("--verbose", action="store_true")

    return parser


def cmd_ingest(force: bool) -> int:
    pipeline = IngestionPipeline()
    result = pipeline.run(force=force)
    print(json.dumps(result, indent=2))
    return 0


def cmd_health() -> int:
    pipeline = IngestionPipeline()
    health = pipeline.repository.health_check()
    print(json.dumps(health, indent=2))
    return 0 if health.get("dataset_loaded") else 1


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    configure_logging(getattr(args, "verbose", False))

    try:
        if args.command == "ingest":
            return cmd_ingest(force=args.force)
        if args.command == "health":
            return cmd_health()
    except Exception as exc:  # noqa: BLE001 - CLI top-level handler
        logging.getLogger(__name__).exception("Command failed: %s", exc)
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    parser.print_help()
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
