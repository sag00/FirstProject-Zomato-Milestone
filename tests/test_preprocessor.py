import pandas as pd
import pytest

from src.domain.models import BudgetTier
from src.ingestion.preprocessor import (
    parse_cost,
    parse_cuisines,
    parse_rating,
    Preprocessor,
)


class TestParsingHelpers:
    def test_parse_rating_from_fraction(self):
        assert parse_rating("4.5/5") == 4.5

    def test_parse_rating_invalid(self):
        assert parse_rating("NEW") is None
        assert parse_rating("-") is None

    def test_parse_cuisines_splits_and_lowercases(self):
        assert parse_cuisines("Italian, Chinese, Cafe") == [
            "italian",
            "chinese",
            "cafe",
        ]

    def test_parse_cost_from_text(self):
        assert parse_cost("₹1,500 for two") == 1500
        assert parse_cost(800) == 800


class TestPreprocessor:
    def test_preprocess_sample_rows(self, preprocessor: Preprocessor, sample_raw_rows):
        df = pd.DataFrame(sample_raw_rows)
        restaurants = preprocessor.preprocess(df)

        assert len(restaurants) == 3
        assert preprocessor.stats["dropped_invalid_rating"] == 1
        assert preprocessor.stats["duplicates_removed"] == 1

    def test_location_alias_new_delhi(self, preprocessor: Preprocessor):
        df = pd.DataFrame(
            [
                {
                    "name": "Test",
                    "rate": "4.0/5",
                    "cuisines": "North Indian",
                    "approx_cost(for two people)": "600",
                    "listed_in(city)": "New Delhi",
                }
            ]
        )
        restaurants = preprocessor.preprocess(df)
        assert restaurants[0].location == "delhi"

    def test_budget_tiers_assigned(self, preprocessor: Preprocessor, sample_raw_rows):
        restaurants = preprocessor.preprocess(pd.DataFrame(sample_raw_rows))
        tiers = {r.budget_tier for r in restaurants}
        assert tiers.issubset({BudgetTier.LOW, BudgetTier.MEDIUM, BudgetTier.HIGH})

    def test_empty_dataframe(self, preprocessor: Preprocessor):
        assert preprocessor.preprocess(pd.DataFrame()) == []
