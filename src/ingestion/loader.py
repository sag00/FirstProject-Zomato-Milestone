from __future__ import annotations

import logging
import time
from typing import Any

import pandas as pd
from datasets import load_dataset

logger = logging.getLogger(__name__)

MAX_RETRIES = 3
RETRY_BACKOFF_SECONDS = 2.0


class DatasetLoadError(Exception):
    """Raised when the Hugging Face dataset cannot be loaded."""


class DatasetLoader:
    """Loads raw restaurant records from Hugging Face."""

    def __init__(self, dataset_id: str) -> None:
        self.dataset_id = dataset_id

    def load(self) -> pd.DataFrame:
        last_error: Exception | None = None

        for attempt in range(1, MAX_RETRIES + 1):
            try:
                logger.info(
                    "Loading dataset %s (attempt %d/%d)",
                    self.dataset_id,
                    attempt,
                    MAX_RETRIES,
                )
                start = time.perf_counter()
                dataset = load_dataset(self.dataset_id, split="train")
                df = dataset.to_pandas()
                duration_ms = int((time.perf_counter() - start) * 1000)
                logger.info(
                    "Loaded %d raw rows from Hugging Face in %d ms",
                    len(df),
                    duration_ms,
                )
                return df
            except Exception as exc:  # noqa: BLE001 - retry on any load failure
                last_error = exc
                logger.warning("Dataset load failed: %s", exc)
                if attempt < MAX_RETRIES:
                    time.sleep(RETRY_BACKOFF_SECONDS * attempt)

        raise DatasetLoadError(
            f"Failed to load dataset '{self.dataset_id}' after {MAX_RETRIES} attempts"
        ) from last_error

    @staticmethod
    def from_records(records: list[dict[str, Any]]) -> pd.DataFrame:
        """Load from in-memory records (used in tests)."""
        return pd.DataFrame(records)
