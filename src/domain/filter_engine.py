from __future__ import annotations

import logging
import time
from typing import Literal

from pydantic import BaseModel

from src.config import Settings, get_settings
from src.domain.location import normalize_location
from src.domain.models import BudgetTier, Restaurant, UserPreferences
from src.infrastructure.logging_config import log_filter_applied
from src.ingestion.repository import RestaurantRepository

logger = logging.getLogger(__name__)

AdditionalMatchMode = Literal["or", "and"]


class FilterMetadata(BaseModel):
    candidate_count: int
    total_matched: int
    filters_applied: list[str]
    duration_ms: int
    max_candidates: int


class FilterResult(BaseModel):
    candidates: list[Restaurant]
    metadata: FilterMetadata


class FilterEngine:
    """
    Deterministically narrows restaurants using user preferences.

    Pipeline: location → cuisine → min_rating → budget → additional → sort → cap
    """

    def __init__(
        self,
        restaurants: list[Restaurant] | None = None,
        repository: RestaurantRepository | None = None,
        settings: Settings | None = None,
        max_candidates: int | None = None,
        additional_match_mode: AdditionalMatchMode = "or",
    ) -> None:
        self.settings = settings or get_settings()
        self.max_candidates = max_candidates if max_candidates is not None else self.settings.max_candidates
        self.additional_match_mode = additional_match_mode

        if restaurants is not None:
            self._restaurants = restaurants
        elif repository is not None:
            self._restaurants = repository.get_all()
        else:
            repo = RestaurantRepository(
                data_path=self.settings.data_path,
                schema_version=self.settings.schema_version,
            )
            self._restaurants = repo.load()

    @property
    def restaurants(self) -> list[Restaurant]:
        return self._restaurants

    def filter(self, prefs: UserPreferences) -> FilterResult:
        start = time.perf_counter()
        filters_applied: list[str] = []

        candidates = list(self._restaurants)

        candidates, applied = self._apply_location(candidates, prefs.location)
        filters_applied.extend(applied)

        candidates, applied = self._apply_cuisine(candidates, prefs.cuisine)
        filters_applied.extend(applied)

        candidates, applied = self._apply_min_rating(candidates, prefs.min_rating)
        filters_applied.extend(applied)

        candidates, applied = self._apply_budget(candidates, prefs.budget)
        filters_applied.extend(applied)

        candidates, applied = self._apply_additional(candidates, prefs.additional)
        filters_applied.extend(applied)

        candidates = sorted(candidates, key=lambda r: r.rating, reverse=True)
        total_matched = len(candidates)
        candidates = candidates[: self.max_candidates]

        duration_ms = int((time.perf_counter() - start) * 1000)
        log_filter_applied(
            logger,
            prefs=prefs.model_dump(),
            candidate_count=len(candidates),
            duration_ms=duration_ms,
        )

        return FilterResult(
            candidates=candidates,
            metadata=FilterMetadata(
                candidate_count=len(candidates),
                total_matched=total_matched,
                filters_applied=filters_applied,
                duration_ms=duration_ms,
                max_candidates=self.max_candidates,
            ),
        )

    def _apply_location(
        self, restaurants: list[Restaurant], location: str
    ) -> tuple[list[Restaurant], list[str]]:
        target = normalize_location(location)
        if not target:
            return restaurants, []

        filtered = [r for r in restaurants if normalize_location(r.location) == target]
        return filtered, [f"location={target}"]

    def _apply_cuisine(
        self, restaurants: list[Restaurant], cuisine: str
    ) -> tuple[list[Restaurant], list[str]]:
        target = cuisine.strip().lower()
        if not target:
            return restaurants, []

        filtered = [
            r
            for r in restaurants
            if any(target in c or c in target for c in r.cuisines)
        ]
        return filtered, [f"cuisine={target}"]

    def _apply_min_rating(
        self, restaurants: list[Restaurant], min_rating: float
    ) -> tuple[list[Restaurant], list[str]]:
        filtered = [r for r in restaurants if r.rating >= min_rating]
        return filtered, [f"min_rating>={min_rating}"]

    def _apply_budget(
        self, restaurants: list[Restaurant], budget: str
    ) -> tuple[list[Restaurant], list[str]]:
        tier = BudgetTier(budget)
        filtered = [r for r in restaurants if r.budget_tier == tier]
        return filtered, [f"budget={tier.value}"]

    def _apply_additional(
        self, restaurants: list[Restaurant], tags: list[str]
    ) -> tuple[list[Restaurant], list[str]]:
        normalized = [t.strip().lower() for t in tags if t and t.strip()]
        if not normalized:
            return restaurants, []

        def matches_tag(restaurant: Restaurant, tag: str) -> bool:
            name = restaurant.name.lower()
            if tag in name:
                return True
            searchable = " ".join(restaurant.highlights).lower()
            return tag in searchable

        if self.additional_match_mode == "and":
            filtered = [
                r
                for r in restaurants
                if all(matches_tag(r, tag) for tag in normalized)
            ]
            label = f"additional(all)={normalized}"
        else:
            filtered = [
                r
                for r in restaurants
                if any(matches_tag(r, tag) for tag in normalized)
            ]
            label = f"additional(any)={normalized}"

        return filtered, [label]
