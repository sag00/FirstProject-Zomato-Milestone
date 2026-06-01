"""Infrastructure CLI: python -m src.infrastructure.cli check-llm"""

from __future__ import annotations

import argparse
import json
import sys

from src.config import get_settings
from src.infrastructure.llm import create_llm_client
from src.infrastructure.llm.base import LLMError
from src.infrastructure.logging_config import setup_logging


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Infrastructure utilities")
    subparsers = parser.add_subparsers(dest="command", required=True)

    check = subparsers.add_parser("check-llm", help="Validate LLM provider configuration")
    check.add_argument(
        "--provider",
        choices=["openai", "ollama", "mock"],
        help="Override LLM_PROVIDER for this check",
    )
    check.add_argument(
        "--ping",
        action="store_true",
        help="Send a minimal completion request (mock always succeeds)",
    )
    return parser


def cmd_check_llm(provider: str | None, ping: bool) -> int:
    settings = get_settings()
    setup_logging(level=settings.log_level)

    selected = provider or settings.llm_provider
    settings.validate_llm_config(provider=selected)  # type: ignore[arg-type]

    result: dict = {
        "provider": selected,
        "model": settings.llm_model,
        "timeout_seconds": settings.llm_timeout_seconds,
        "status": "configured",
    }

    if ping:
        client = create_llm_client(provider=selected)  # type: ignore[arg-type]
        try:
            response = client.complete(
                [{"role": "user", "content": "Reply with the word OK."}],
            )
            result["ping"] = "ok"
            result["sample_response"] = response[:100]
        except LLMError as exc:
            result["ping"] = "failed"
            result["error"] = str(exc)
            print(json.dumps(result, indent=2))
            return 1

    print(json.dumps(result, indent=2))
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        if args.command == "check-llm":
            return cmd_check_llm(args.provider, args.ping)
    except ValueError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    parser.print_help()
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
