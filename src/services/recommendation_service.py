from __future__ import annotations

import logging
import time
from typing import Any

from src.config import Settings, get_settings
from src.domain.filter_engine import FilterEngine
from src.domain.models import RecommendationResponse, RecommendationResult, UserPreferences
from src.infrastructure.llm import create_llm_client
from src.infrastructure.logging_config import log_llm_failure, log_response_served
from src.ingestion.pipeline import IngestionPipeline
from src.ingestion.repository import RestaurantRepository

logger = logging.getLogger(__name__)


class RecommendationService:
    """
    Orchestrates the entire recommendation lifecycle:
    1. Offline/Startup dataset loading & ingestion.
    2. Online preference filtering, prompting, LLM completion, parsing, and response formatting.
    3. Graceful fallback on LLM failures.
    """

    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()
        self.repository = RestaurantRepository(
            data_path=self.settings.data_path,
            schema_version=self.settings.schema_version,
        )
        self._filter_engine: FilterEngine | None = None
        self._llm_client = None

        # Delay PromptBuilder and Parser imports to avoid circular/premature imports
        from src.integration.prompt_builder import PromptBuilder
        from src.integration.response_parser import LLMResponseParser

        self.prompt_builder = PromptBuilder()
        self.response_parser = LLMResponseParser()

    @property
    def llm_client(self) -> Any:
        if self._llm_client is None:
            self._llm_client = create_llm_client(self.settings)
        return self._llm_client

    @property
    def filter_engine(self) -> FilterEngine:
        if self._filter_engine is None:
            if not self.repository.exists():
                logger.info("Restaurant database not found. Ingesting on startup...")
                self.ingest()
            self._filter_engine = FilterEngine(repository=self.repository, settings=self.settings)
        return self._filter_engine

    def ingest(self, force: bool = False) -> dict[str, Any]:
        """Runs the ingestion pipeline and refreshes the FilterEngine."""
        pipeline = IngestionPipeline(
            settings=self.settings,
            repository=self.repository,
        )
        result = pipeline.run(force=force)
        # Refresh filter engine with new data
        self._filter_engine = FilterEngine(repository=self.repository, settings=self.settings)
        return result

    def get_recommendations(self, prefs: UserPreferences) -> RecommendationResponse:
        start_time = time.perf_counter()

        # 1. Filter candidates
        filter_result = self.filter_engine.filter(prefs)
        candidates = filter_result.candidates

        # 2. Check for empty candidate set
        if not candidates:
            duration_ms = int((time.perf_counter() - start_time) * 1000)
            log_response_served(
                logger,
                top_k=0,
                latency_ms=duration_ms,
                llm_used=False,
            )
            return RecommendationResponse(
                summary="No restaurants match the given preferences. Please try broadening your search filters.",
                recommendations=[],
                metadata={
                    "candidateCount": 0,
                    "filtersApplied": filter_result.metadata.filters_applied,
                    "llmUsed": False,
                    "latency_ms": duration_ms,
                },
            )

        # 3. Call LLM
        llm_used = False
        try:
            messages = self.prompt_builder.build(prefs, candidates)
            raw_response = self.llm_client.complete(messages, json_mode=True)
            recommendations, summary = self.response_parser.parse(raw_response, candidates)
            llm_used = True
        except Exception as exc:
            log_llm_failure(logger, error=str(exc), fallback_used=True)
            logger.warning(f"LLM call failed: {exc}. Falling back to rating-sorted recommendations.")

            # Fallback path: rating-sorted Top-K candidates with generic description
            recommendations = []
            for idx, c in enumerate(candidates[:prefs.top_k], start=1):
                explanation = (
                    f"Highly rated restaurant '{c.name}' in {c.location} "
                    f"offering {', '.join(c.cuisines)} matching your criteria."
                )
                recommendations.append(
                    RecommendationResult(
                        rank=idx,
                        restaurant=c,
                        explanation=explanation,
                    )
                )
            summary = "We had trouble connecting to the AI recommender. Here are the top-rated matching options."

        # Truncate recommendations if LLM returned more than top_k
        recommendations = recommendations[:prefs.top_k]

        duration_ms = int((time.perf_counter() - start_time) * 1000)
        log_response_served(
            logger,
            top_k=len(recommendations),
            latency_ms=duration_ms,
            llm_used=llm_used,
        )

        return RecommendationResponse(
            summary=summary,
            recommendations=recommendations,
            metadata={
                "candidateCount": len(candidates),
                "filtersApplied": filter_result.metadata.filters_applied,
                "llmUsed": llm_used,
                "latency_ms": duration_ms,
            },
        )

    def health_check(self) -> dict[str, Any]:
        """Provides status check on database loading state."""
        repo_health = self.repository.health_check()
        return {
            "datasetLoaded": repo_health["dataset_loaded"],
            "rowCount": repo_health["row_count"],
            "dataPath": str(repo_health["data_path"]),
            "schemaVersion": repo_health["schema_version"],
        }
