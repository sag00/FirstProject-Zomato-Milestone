from __future__ import annotations

import json
import logging
from pathlib import Path

import pandas as pd

from src.domain.models import Restaurant
from src.ingestion.preprocessor import dataframe_to_restaurants, restaurants_to_dataframe

logger = logging.getLogger(__name__)

class RestaurantRepository:
    """Persists and loads preprocessed restaurants from Parquet."""

    def __init__(self, data_path: Path, schema_version: int = 1) -> None:
        self.data_path = Path(data_path)
        self.schema_version = schema_version
        self._restaurants: list[Restaurant] = []
        self._loaded = False

    @property
    def metadata_path(self) -> Path:
        return self.data_path.with_name(f"{self.data_path.stem}.meta.json")

    def exists(self) -> bool:
        return self.data_path.is_file() and self.data_path.stat().st_size > 0

    def save(self, restaurants: list[Restaurant], dataset_id: str) -> None:
        if not restaurants:
            raise ValueError("Cannot save empty restaurant list")

        self.data_path.parent.mkdir(parents=True, exist_ok=True)
        df = restaurants_to_dataframe(restaurants)
        df["schema_version"] = self.schema_version

        temp_path = self.data_path.with_suffix(".tmp.parquet")
        df.to_parquet(temp_path, index=False)
        temp_path.replace(self.data_path)

        metadata = {
            "schema_version": self.schema_version,
            "row_count": len(restaurants),
            "dataset_id": dataset_id,
        }
        self.metadata_path.write_text(json.dumps(metadata, indent=2), encoding="utf-8")

        self._restaurants = restaurants
        self._loaded = True
        logger.info("Saved %d restaurants to %s", len(restaurants), self.data_path)

    def load(self, force: bool = False) -> list[Restaurant]:
        if self._loaded and self._restaurants and not force:
            return self._restaurants

        if not self.exists():
            raise FileNotFoundError(f"Restaurant data not found at {self.data_path}")

        df = pd.read_parquet(self.data_path)
        if df.empty:
            raise ValueError(f"Restaurant data file is empty: {self.data_path}")

        file_schema = int(df["schema_version"].iloc[0]) if "schema_version" in df.columns else 1
        if file_schema != self.schema_version:
            raise ValueError(
                f"Schema version mismatch: file={file_schema}, expected={self.schema_version}"
            )

        self._restaurants = dataframe_to_restaurants(df)
        self._loaded = True
        logger.info("Loaded %d restaurants from %s", len(self._restaurants), self.data_path)
        return self._restaurants

    def get_all(self) -> list[Restaurant]:
        if not self._loaded:
            return self.load()
        return list(self._restaurants)

    def count(self) -> int:
        if self._loaded:
            return len(self._restaurants)
        if self.exists():
            metadata = self._read_metadata()
            if metadata and "row_count" in metadata:
                return int(metadata["row_count"])
            return len(pd.read_parquet(self.data_path))
        return 0

    def health_check(self) -> dict[str, object]:
        loaded = self._loaded and bool(self._restaurants)
        row_count = len(self._restaurants) if loaded else self.count()
        return {
            "dataset_loaded": loaded or self.exists(),
            "row_count": row_count,
            "data_path": str(self.data_path),
            "schema_version": self.schema_version,
        }

    def _read_metadata(self) -> dict | None:
        if not self.metadata_path.exists():
            return None
        try:
            return json.loads(self.metadata_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            return None

    def is_cache_valid(self, dataset_id: str) -> bool:
        if not self.exists():
            return False
        metadata = self._read_metadata()
        if not metadata:
            return True
        return (
            metadata.get("dataset_id") == dataset_id
            and metadata.get("schema_version") == self.schema_version
            and metadata.get("row_count", 0) > 0
        )
