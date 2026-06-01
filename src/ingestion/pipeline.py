from __future__ import annotations

import logging
import time
from typing import Any

import pandas as pd

from src.config import Settings, get_settings
from src.domain.models import Restaurant
from src.infrastructure.logging_config import log_ingestion_complete
from src.ingestion.loader import DatasetLoader
from src.ingestion.preprocessor import Preprocessor
from src.ingestion.repository import RestaurantRepository

logger = logging.getLogger(__name__)


class IngestionPipeline:
    """Orchestrates load → preprocess → persist."""

    def __init__(
        self,
        settings: Settings | None = None,
        loader: DatasetLoader | None = None,
        preprocessor: Preprocessor | None = None,
        repository: RestaurantRepository | None = None,
    ) -> None:
        self.settings = settings or get_settings()
        self.loader = loader or DatasetLoader(self.settings.hf_dataset_id)
        self.preprocessor = preprocessor or Preprocessor(
            budget_low_max=self.settings.budget_low_max,
            budget_medium_max=self.settings.budget_medium_max,
        )
        self.repository = repository or RestaurantRepository(
            data_path=self.settings.data_path,
            schema_version=self.settings.schema_version,
        )

    def run(
        self,
        force: bool = False,
        raw_df: pd.DataFrame | None = None,
    ) -> dict[str, Any]:
        start = time.perf_counter()

        if not force and self.repository.is_cache_valid(self.settings.hf_dataset_id):
            restaurants = self.repository.load()
            duration_ms = int((time.perf_counter() - start) * 1000)
            result = {
                "status": "skipped",
                "row_count": len(restaurants),
                "duration_ms": duration_ms,
                "message": "Using cached parquet (use --force to re-ingest)",
            }
            log_ingestion_complete(
                logger,
                row_count=result["row_count"],
                duration_ms=duration_ms,
                status="skipped",
            )
            return result

        if raw_df is None:
            raw_df = self.loader.load()

        restaurants = self.preprocessor.preprocess(raw_df)
        if not restaurants:
            raise ValueError("No valid restaurants after preprocessing")

        retention_rate = len(restaurants) / max(len(raw_df), 1)
        if retention_rate < 0.1:
            logger.warning(
                "Low retention rate after preprocessing: %.1f%%",
                retention_rate * 100,
            )

        self.settings.ensure_data_dir()
        self.repository.save(restaurants, dataset_id=self.settings.hf_dataset_id)

        duration_ms = int((time.perf_counter() - start) * 1000)
        result = {
            "status": "completed",
            "row_count": len(restaurants),
            "raw_rows": len(raw_df),
            "retention_rate": round(retention_rate, 4),
            "duration_ms": duration_ms,
            "stats": self.preprocessor.stats,
            "data_path": str(self.settings.data_path),
        }
        log_ingestion_complete(
            logger,
            row_count=result["row_count"],
            duration_ms=duration_ms,
            status="completed",
        )
        return result
