import pytest
from src.config import Settings
from src.domain.filter_engine import FilterEngine
from src.domain.models import BudgetTier, Restaurant, UserPreferences
from src.infrastructure.llm.mock_client import MockLLMClient
from src.integration.prompt_builder import PromptBuilder
from src.integration.response_parser import LLMResponseParser
from src.services.recommendation_service import RecommendationService


@pytest.fixture
def test_candidates() -> list[Restaurant]:
    return [
        Restaurant(
            id="res-123",
            name="Italian Corner",
            location="Delhi",
            cuisines=["italian", "pizza"],
            rating=4.5,
            cost_for_two=1200,
            budget_tier=BudgetTier.MEDIUM,
            highlights=["family-friendly", "dine-out"],
        ),
        Restaurant(
            id="res-456",
            name="Delhi Darbar",
            location="Delhi",
            cuisines=["italian", "north indian"],  # Include 'italian' so it passes filters
            rating=4.2,
            cost_for_two=900,
            budget_tier=BudgetTier.MEDIUM,
            highlights=["quick bites", "family-friendly"],  # Include 'family-friendly' so it passes filters
        ),
    ]


@pytest.fixture
def test_prefs() -> UserPreferences:
    return UserPreferences(
        location="Delhi",
        budget="medium",
        cuisine="Italian",
        minRating=4.0,
        additional=["family-friendly"],
        topK=2,
    )


def test_prompt_builder_structure(test_prefs, test_candidates):
    builder = PromptBuilder()
    messages = builder.build(test_prefs, test_candidates)

    assert len(messages) == 2
    assert messages[0]["role"] == "system"
    assert messages[1]["role"] == "user"
    assert "Italian Corner" in messages[1]["content"]
    assert "Delhi Darbar" in messages[1]["content"]


def test_response_parser_parsing_and_grounding(test_candidates):
    raw_llm_json = """
    ```json
    {
      "summary": "Great Italian choices for you.",
      "recommendations": [
        {
          "restaurant_id": "res-123",
          "rank": 1,
          "explanation": "Perfect fit because of italian food."
        },
        {
          "restaurant_id": "res-999",
          "rank": 2,
          "explanation": "Hallucinated restaurant"
        }
      ]
    }
    ```
    """
    parser = LLMResponseParser()
    recs, summary = parser.parse(raw_llm_json, test_candidates)

    # Grounds res-123, filters out res-999 (not in candidates list)
    assert len(recs) == 1
    assert recs[0].restaurant.id == "res-123"
    assert recs[0].rank == 1
    assert recs[0].explanation == "Perfect fit because of italian food."
    assert summary == "Great Italian choices for you."


def test_recommendation_service_success_flow(test_prefs, test_candidates):
    # Setup service with mock provider
    settings = Settings(llm_provider="mock")
    service = RecommendationService(settings=settings)

    # Override internal catalog in service's filter engine
    service._filter_engine = FilterEngine(restaurants=test_candidates, settings=settings)

    # Mock the LLM client to return valid recommendations JSON
    mock_json = """
    {
      "summary": "These are the recommendations.",
      "recommendations": [
        {
          "restaurant_id": "res-123",
          "rank": 1,
          "explanation": "Top choice."
        },
        {
          "restaurant_id": "res-456",
          "rank": 2,
          "explanation": "Second choice."
        }
      ]
    }
    """
    service._llm_client = MockLLMClient(settings, response=mock_json)

    response = service.get_recommendations(test_prefs)

    assert response.summary == "These are the recommendations."
    assert len(response.recommendations) == 2
    assert response.recommendations[0].restaurant.name == "Italian Corner"
    assert response.recommendations[0].rank == 1
    assert response.metadata["llmUsed"] is True


def test_recommendation_service_empty_candidates(test_prefs):
    settings = Settings(llm_provider="mock")
    service = RecommendationService(settings=settings)
    service._filter_engine = FilterEngine(restaurants=[], settings=settings)

    response = service.get_recommendations(test_prefs)

    assert len(response.recommendations) == 0
    assert response.metadata["llmUsed"] is False
    assert "No restaurants match" in response.summary


def test_recommendation_service_fallback_on_failure(test_prefs, test_candidates):
    settings = Settings(llm_provider="mock")
    service = RecommendationService(settings=settings)
    service._filter_engine = FilterEngine(restaurants=test_candidates, settings=settings)

    # Force error by making MockLLMClient return invalid JSON
    service._llm_client = MockLLMClient(settings, response="invalid_json_here")

    response = service.get_recommendations(test_prefs)

    assert len(response.recommendations) == 2
    assert response.metadata["llmUsed"] is False
    assert "trouble connecting" in response.summary
    assert response.recommendations[0].restaurant.id == "res-123"  # sorted by rating desc
    assert "Highly rated restaurant" in response.recommendations[0].explanation


def test_recommendation_service_health_check(test_candidates):
    settings = Settings(llm_provider="mock")
    service = RecommendationService(settings=settings)
    service.repository._restaurants = test_candidates
    service.repository._loaded = True

    health = service.health_check()
    assert health["datasetLoaded"] is True
    assert health["rowCount"] == 2
