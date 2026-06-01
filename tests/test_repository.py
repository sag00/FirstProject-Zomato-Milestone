from pathlib import Path

import pandas as pd
import pytest

from src.domain.models import BudgetTier, Restaurant
from src.ingestion.pipeline import IngestionPipeline
from src.ingestion.preprocessor import Preprocessor
from src.ingestion.repository import RestaurantRepository


@pytest.fixture
def sample_restaurants() -> list[Restaurant]:
    return [
        Restaurant(
            id="abc123",
            name="Truffles",
            location="bangalore",
            cuisines=["italian", "cafe"],
            rating=4.4,
            cost_for_two=1500,
            budget_tier=BudgetTier.HIGH,
            address="St. Marks Road",
            highlights=["casual dining"],
        )
    ]


def test_save_and_load_roundtrip(tmp_path: Path, sample_restaurants: list[Restaurant]):
    data_path = tmp_path / "restaurants.parquet"
    repo = RestaurantRepository(data_path=data_path, schema_version=1)

    repo.save(sample_restaurants, dataset_id="test/dataset")
    loaded = repo.load()

    assert len(loaded) == 1
    assert loaded[0].name == "Truffles"
    assert loaded[0].cuisines == ["italian", "cafe"]
    assert repo.health_check()["row_count"] == 1


def test_cache_valid(tmp_path: Path, sample_restaurants: list[Restaurant]):
    data_path = tmp_path / "restaurants.parquet"
    repo = RestaurantRepository(data_path=data_path, schema_version=1)
    repo.save(sample_restaurants, dataset_id="test/dataset")

    assert repo.is_cache_valid("test/dataset") is True
    assert repo.is_cache_valid("other/dataset") is False


def test_pipeline_skips_when_cache_valid(tmp_path: Path, sample_raw_rows: list[dict]):
    data_path = tmp_path / "restaurants.parquet"
    from src.config import Settings

    settings = Settings(
        data_path=data_path,
        hf_dataset_id="test/dataset",
        schema_version=1,
    )

    pipeline = IngestionPipeline(
        settings=settings,
        preprocessor=Preprocessor(),
        repository=RestaurantRepository(data_path=data_path, schema_version=1),
    )

    first = pipeline.run(force=False, raw_df=pd.DataFrame(sample_raw_rows))
    assert first["status"] == "completed"

    second = pipeline.run(force=False, raw_df=pd.DataFrame(sample_raw_rows))
    assert second["status"] == "skipped"
    assert second["row_count"] == first["row_count"]
