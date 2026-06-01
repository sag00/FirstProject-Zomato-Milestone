"""CLI for recommendations: python -m src.integration.cli recommend --prefs-file prefs.json"""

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
from src.infrastructure.llm import create_llm_client
from src.infrastructure.logging_config import setup_logging
from src.integration.prompt_builder import PromptBuilder
from src.integration.response_parser import LLMResponseParser

logger = logging.getLogger(__name__)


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


def format_recommendations_table(recommendations: list, summary: str | None) -> str:
    lines = [""]
    if summary:
        lines.append(f"AI Summary: {summary}")
        lines.append("-" * 90)

    if not recommendations:
        lines.append("No recommendations returned.")
        return "\n".join(lines)

    for rec in recommendations:
        r = rec.restaurant
        cuisines = ", ".join(r.cuisines)
        lines.append(
            f"#{rec.rank} {r.name:<30} | {r.location:<12} | "
            f"Rating: {r.rating:.1f} | {r.budget_tier.value:<6} | INR {r.cost_for_two}"
        )
        lines.append(f"   Why: {rec.explanation}")
        lines.append("-" * 90)

    return "\n".join(lines)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Zomato restaurant recommender (Phase 4)")
    subparsers = parser.add_subparsers(dest="command", required=True)

    recommend_parser = subparsers.add_parser(
        "recommend",
        help="Get AI restaurant recommendations",
    )
    recommend_parser.add_argument(
        "--prefs",
        type=str,
        help="JSON string of user preferences",
    )
    recommend_parser.add_argument(
        "--prefs-file",
        type=Path,
        help="Path to JSON file with user preferences",
    )
    recommend_parser.add_argument(
        "--json",
        action="store_true",
        help="Output full result as JSON",
    )
    recommend_parser.add_argument("--verbose", action="store_true")

    return parser


def print_safe(text: str, file=sys.stdout) -> None:
    encoding = getattr(file, "encoding", "utf-8") or "utf-8"
    file.write(text.encode(encoding, errors="replace").decode(encoding) + "\n")


def cmd_recommend(
    prefs_json: str | None,
    prefs_file: Path | None,
    as_json: bool,
) -> int:
    prefs = load_preferences(prefs_json, prefs_file)

    # 1. Deterministic Filtering
    filter_engine = FilterEngine()
    filter_result = filter_engine.filter(prefs)

    if not filter_result.candidates:
        if as_json:
            print_safe(json.dumps({"summary": "No matching candidates found.", "recommendations": [], "metadata": filter_result.metadata.model_dump()}, indent=2))
        else:
            print_safe("No restaurants match the given preferences. Try broadening your filters.")
        return 0

    # 2. LLM Recommendation
    settings = get_settings()
    llm_client = create_llm_client(settings)

    prompt_builder = PromptBuilder()
    messages = prompt_builder.build(prefs, filter_result.candidates)

    raw_response = llm_client.complete(messages, json_mode=True)

    parser = LLMResponseParser()
    recommendations, summary = parser.parse(raw_response, filter_result.candidates)

    if as_json:
        print_safe(
            json.dumps(
                {
                    "summary": summary,
                    "recommendations": [
                        {
                            "rank": r.rank,
                            "restaurant": r.restaurant.model_dump(),
                            "explanation": r.explanation,
                        }
                        for r in recommendations
                    ],
                    "metadata": filter_result.metadata.model_dump(),
                },
                indent=2,
            )
        )
    else:
        print_safe(format_recommendations_table(recommendations, summary))

    return 0


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    configure_logging(getattr(args, "verbose", False))

    try:
        if args.command == "recommend":
            return cmd_recommend(args.prefs, args.prefs_file, args.json)
    except (ValidationError, ValueError, FileNotFoundError, json.JSONDecodeError) as exc:
        print_safe(f"Error: {exc}", file=sys.stderr)
        return 1
    except Exception as exc:  # noqa: BLE001
        logging.getLogger(__name__).exception("Command failed: %s", exc)
        print_safe(f"Error: {exc}", file=sys.stderr)
        return 1

    parser.print_help()
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
