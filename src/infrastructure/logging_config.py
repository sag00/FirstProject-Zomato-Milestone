"""Structured logging helpers per architecture §11.2."""

from __future__ import annotations

import logging
import sys
from typing import Any


class StructuredFormatter(logging.Formatter):
    """Formats log records as: LEVEL | logger | event=key | field=value ..."""

    def format(self, record: logging.LogRecord) -> str:
        base = super().format(record)
        extras = getattr(record, "structured_fields", None)
        if not extras:
            return base

        parts = [f"{key}={_format_value(value)}" for key, value in extras.items()]
        return f"{base} | {' | '.join(parts)}"


def _format_value(value: Any) -> str:
    if isinstance(value, (dict, list)):
        return repr(value)
    return str(value).replace("\n", " ")


def setup_logging(level: str = "INFO") -> None:
    """Configure root logger with structured formatter."""
    root = logging.getLogger()
    if root.handlers:
        return

    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(
        StructuredFormatter("%(asctime)s | %(levelname)s | %(name)s | %(message)s")
    )
    root.addHandler(handler)
    root.setLevel(getattr(logging, level.upper(), logging.INFO))


def _log_with_fields(
    logger: logging.Logger,
    level: int,
    message: str,
    fields: dict[str, Any],
) -> None:
    record = logger.makeRecord(
        logger.name,
        level,
        "(unknown file)",
        0,
        message,
        (),
        None,
    )
    record.structured_fields = fields  # type: ignore[attr-defined]
    logger.handle(record)


def log_ingestion_complete(
    logger: logging.Logger,
    *,
    row_count: int,
    duration_ms: int,
    status: str = "completed",
) -> None:
    _log_with_fields(
        logger,
        logging.INFO,
        "Ingestion complete",
        {"event": "ingestion_complete", "row_count": row_count, "duration_ms": duration_ms, "status": status},
    )


def log_filter_applied(
    logger: logging.Logger,
    *,
    prefs: dict[str, Any],
    candidate_count: int,
    duration_ms: int,
) -> None:
    _log_with_fields(
        logger,
        logging.DEBUG,
        "Filter applied",
        {
            "event": "filter_applied",
            "prefs": prefs,
            "candidate_count": candidate_count,
            "duration_ms": duration_ms,
        },
    )


def log_llm_request(
    logger: logging.Logger,
    *,
    model: str,
    provider: str,
    token_estimate: int | None = None,
) -> None:
    fields: dict[str, Any] = {
        "event": "llm_request",
        "model": model,
        "provider": provider,
    }
    if token_estimate is not None:
        fields["token_estimate"] = token_estimate
    _log_with_fields(logger, logging.INFO, "LLM request", fields)


def log_llm_failure(
    logger: logging.Logger,
    *,
    error: str,
    fallback_used: bool,
) -> None:
    _log_with_fields(
        logger,
        logging.ERROR,
        "LLM failure",
        {"event": "llm_failure", "error": error, "fallback_used": fallback_used},
    )


def log_response_served(
    logger: logging.Logger,
    *,
    top_k: int,
    latency_ms: int,
    llm_used: bool,
) -> None:
    _log_with_fields(
        logger,
        logging.INFO,
        "Response served",
        {
            "event": "response_served",
            "top_k": top_k,
            "latency_ms": latency_ms,
            "llm_used": llm_used,
        },
    )
