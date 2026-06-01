import json

import pandas as pd
import pytest
from pydantic import ValidationError

from src.domain.filter_engine import FilterEngine
from src.domain.models import BudgetTier, Restaurant, UserPreferences
from src.ingestion.preprocessor import Preprocessor


@pytest.fixture
def restaurant_catalog() -> list[Restaurant]:
    """Curated catalog for deterministic filter tests."""
    return [
        Restaurant(
            id="1",
            name="Italian Corner",
            location="delhi",
            cuisines=["italian", "pizza"],
            rating=4.5,
            cost_for_two=1200,
            budget_tier=BudgetTier.MEDIUM,
            highlights=["family-friendly", "dine-out"],
        ),
        Restaurant(
            id="2",
            name="Delhi Darbar",
            location="delhi",
            cuisines=["north indian", "mughlai"],
            rating=4.2,
            cost_for_two=900,
            budget_tier=BudgetTier.MEDIUM,
            highlights=["quick bites"],
        ),
        Restaurant(
            id="3",
            name="Bangalore Italian Hub",
            location="bangalore",
            cuisines=["italian"],
            rating=4.6,
            cost_for_two=1500,
            budget_tier=BudgetTier.HIGH,
            highlights=["cafe"],
        ),
        Restaurant(
            id="4",
            name="Budget Bites",
            location="delhi",
            cuisines=["italian", "cafe"],
            rating=3.8,
            cost_for_two=400,
            budget_tier=BudgetTier.LOW,
            highlights=["quick service"],
        ),
        Restaurant(
            id="5",
            name="Fine Dine Delhi",
            location="delhi",
            cuisines=["italian", "continental"],
            rating=4.1,
            cost_for_two=2500,
            budget_tier=BudgetTier.HIGH,
            highlights=["fine dining"],
        ),
    ]


@pytest.fixture
def filter_engine(restaurant_catalog: list[Restaurant]) -> FilterEngine:
    return FilterEngine(restaurants=restaurant_catalog, max_candidates=30)


class TestUserPreferencesValidation:
    def test_rejects_empty_location(self):
        with pytest.raises(ValidationError):
            UserPreferences(
                location="  ",
                budget="medium",
                cuisine="italian",
                min_rating=4.0,
            )

    def test_accepts_min_rating_alias(self):
        prefs = UserPreferences.model_validate(
            {
                "location": "Delhi",
                "budget": "medium",
                "cuisine": "Italian",
                "minRating": 4.0,
            }
        )
        assert prefs.min_rating == 4.0


class TestFilterEngine:
    def test_combined_delhi_italian_medium_rating(
        self, filter_engine: FilterEngine
    ):
        prefs = UserPreferences(
            location="Delhi",
            budget="medium",
            cuisine="Italian",
            min_rating=4.0,
        )
        result = filter_engine.filter(prefs)

        assert len(result.candidates) == 1
        assert result.candidates[0].name == "Italian Corner"
        assert result.metadata.candidate_count == 1
        assert "location=delhi" in result.metadata.filters_applied

    def test_location_case_insensitive(self, filter_engine: FilterEngine):
        prefs = UserPreferences(
            location="DELHI",
            budget="low",
            cuisine="italian",
            min_rating=0,
        )
        result = filter_engine.filter(prefs)
        names = {r.name for r in result.candidates}
        assert "Budget Bites" in names

    def test_min_rating_boundary(self, filter_engine: FilterEngine):
        prefs = UserPreferences(
            location="delhi",
            budget="medium",
            cuisine="italian",
            min_rating=4.1,
        )
        result = filter_engine.filter(prefs)
        assert len(result.candidates) == 1
        assert result.candidates[0].name == "Italian Corner"

    def test_empty_result_no_exception(self, filter_engine: FilterEngine):
        prefs = UserPreferences(
            location="delhi",
            budget="medium",
            cuisine="japanese",
            min_rating=4.0,
        )
        result = filter_engine.filter(prefs)
        assert result.candidates == []
        assert result.metadata.candidate_count == 0

    def test_additional_tags_or_mode(self, filter_engine: FilterEngine):
        prefs = UserPreferences(
            location="delhi",
            budget="medium",
            cuisine="north indian",
            min_rating=0,
            additional=["quick"],
        )
        result = filter_engine.filter(prefs)
        assert len(result.candidates) == 1
        assert result.candidates[0].name == "Delhi Darbar"

    def test_additional_tags_and_mode(self, restaurant_catalog: list[Restaurant]):
        engine = FilterEngine(
            restaurants=restaurant_catalog,
            additional_match_mode="and",
        )
        prefs = UserPreferences(
            location="delhi",
            budget="medium",
            cuisine="italian",
            min_rating=4.0,
            additional=["family-friendly", "dine-out"],
        )
        result = engine.filter(prefs)
        assert len(result.candidates) == 1
        assert result.candidates[0].name == "Italian Corner"

    def test_cap_max_candidates(self):
        many = [
            Restaurant(
                id=str(i),
                name=f"Italian Place {i}",
                location="delhi",
                cuisines=["italian"],
                rating=3.0 + (i % 5) * 0.2,
                cost_for_two=1000,
                budget_tier=BudgetTier.MEDIUM,
            )
            for i in range(10)
        ]
        engine = FilterEngine(restaurants=many, max_candidates=3)
        prefs = UserPreferences(
            location="delhi",
            budget="medium",
            cuisine="italian",
            min_rating=0,
        )
        result = engine.filter(prefs)
        assert len(result.candidates) == 3
        assert result.metadata.total_matched == 10
        ratings = [r.rating for r in result.candidates]
        assert ratings == sorted(ratings, reverse=True)

    def test_sort_by_rating_desc(self, filter_engine: FilterEngine):
        prefs = UserPreferences(
            location="delhi",
            budget="medium",
            cuisine="italian",
            min_rating=0,
        )
        result = filter_engine.filter(prefs)
        ratings = [r.rating for r in result.candidates]
        assert ratings == sorted(ratings, reverse=True)


class TestFilterWithPreprocessor:
    def test_preprocessed_sample_rows(self, sample_raw_rows: list[dict]):
        restaurants = Preprocessor().preprocess(pd.DataFrame(sample_raw_rows))
        engine = FilterEngine(restaurants=restaurants)
        prefs = UserPreferences(
            location="indiranagar",
            budget="medium",
            cuisine="biryani",
            min_rating=4.0,
        )
        result = engine.filter(prefs)
        assert all(r.location == "indiranagar" for r in result.candidates)
        assert all("biryani" in c for r in result.candidates for c in r.cuisines)


class TestFilterCLI:
    def test_load_preferences_from_dict(self):
        from src.domain.cli import load_preferences

        prefs = load_preferences(
            json.dumps(
                {
                    "location": "Delhi",
                    "budget": "medium",
                    "cuisine": "Italian",
                    "min_rating": 4.0,
                }
            ),
            None,
        )
        assert prefs.location == "Delhi"
