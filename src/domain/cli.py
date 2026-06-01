"""CLI for filtering: python -m src.domain.cli filter --prefs-file prefs.json"""

from __future__ import annotations

import argparse
import json
import logging
import sys
from pathlib import Path

from pydantic import ValidationError

from src.config import get_settings
from src.domain.filter_engine import FilterEngine
from src.domain.models import UserPreferences
from src.infrastructure.logging_config import setup_logging


def configure_logging(verbose: bool = False) -> None:
    settings = get_settings()
    level = "DEBUG" if verbose else settings.log_level
    setup_logging(level=level)


def load_preferences(prefs_json: str | None, prefs_file: Path | None) -> UserPreferences:
    if prefs_json:
        data = json.loads(prefs_json)
    elif prefs_file:
        data = json.loads(prefs_file.read_text(encoding="utf-8"))
    else:
        raise ValueError("Provide --prefs or --prefs-file")

    return UserPreferences.model_validate(data)


def format_candidate_table(result) -> str:
    lines = [
        "",
        f"Matched: {result.metadata.total_matched} | "
        f"Returned: {result.metadata.candidate_count} | "
        f"Duration: {result.metadata.duration_ms}ms",
        f"Filters: {', '.join(result.metadata.filters_applied)}",
        "-" * 90,
    ]

    if not result.candidates:
        lines.append("No restaurants match the given preferences.")
        return "\n".join(lines)

    for index, restaurant in enumerate(result.candidates, start=1):
        cuisines = ", ".join(restaurant.cuisines)
        lines.append(
            f"{index:>2}. {restaurant.name:<30} | {restaurant.location:<12} | "
            f"Rating: {restaurant.rating:.1f} | {restaurant.budget_tier.value:<6} | "
            f"INR {restaurant.cost_for_two} | {cuisines}"
        )

    return "\n".join(lines)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Zomato restaurant filter (Phase 2)")
    subparsers = parser.add_subparsers(dest="command", required=True)

    filter_parser = subparsers.add_parser(
        "filter",
        help="Filter restaurants by preferences (no LLM)",
    )
    filter_parser.add_argument(
        "--prefs",
        type=str,
        help="JSON string of user preferences",
    )
    filter_parser.add_argument(
        "--prefs-file",
        type=Path,
        help="Path to JSON file with user preferences",
    )
    filter_parser.add_argument(
        "--json",
        action="store_true",
        help="Output full result as JSON instead of table",
    )
    filter_parser.add_argument("--verbose", action="store_true")

    return parser


def cmd_filter(
    prefs_json: str | None,
    prefs_file: Path | None,
    as_json: bool,
) -> int:
    prefs = load_preferences(prefs_json, prefs_file)
    engine = FilterEngine()
    result = engine.filter(prefs)

    if as_json:
        print(
            json.dumps(
                {
                    "candidates": [r.model_dump() for r in result.candidates],
                    "metadata": result.metadata.model_dump(),
                },
                indent=2,
            )
        )
    else:
        print(format_candidate_table(result))

    return 0


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    configure_logging(getattr(args, "verbose", False))

    try:
        if args.command == "filter":
            return cmd_filter(args.prefs, args.prefs_file, args.json)
    except (ValidationError, ValueError, FileNotFoundError, json.JSONDecodeError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    except Exception as exc:  # noqa: BLE001 - CLI top-level handler
        logging.getLogger(__name__).exception("Command failed: %s", exc)
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    parser.print_help()
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
