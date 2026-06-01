from __future__ import annotations

from enum import Enum
from typing import Literal

from pydantic import BaseModel, Field, field_validator, model_validator

from src.config import get_settings
from src.infrastructure.sanitization import sanitize_additional_tags


class BudgetTier(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class Restaurant(BaseModel):
    id: str
    name: str
    location: str
    cuisines: list[str]
    rating: float = Field(ge=0, le=5)
    cost_for_two: int = Field(ge=0)
    budget_tier: BudgetTier
    address: str | None = None
    highlights: list[str] = Field(default_factory=list)


class UserPreferences(BaseModel):
    location: str
    budget: Literal["low", "medium", "high"]
    cuisine: str
    min_rating: float = Field(ge=0, le=5, alias="minRating")
    additional: list[str] = Field(default_factory=list)
    top_k: int = Field(default=5, ge=1, le=20, alias="topK")

    model_config = {"populate_by_name": True}

    @field_validator("location", "cuisine", mode="before")
    @classmethod
    def strip_required_strings(cls, value: object) -> object:
        if isinstance(value, str):
            return value.strip()
        return value

    @field_validator("additional", mode="before")
    @classmethod
    def normalize_additional_tags(cls, value: object) -> list[str]:
        if value is None:
            return []
        if isinstance(value, str):
            value = [value]
        raw = [str(tag).strip() for tag in value if str(tag).strip()]
        settings = get_settings()
        return sanitize_additional_tags(
            raw,
            max_tags=settings.additional_max_tags,
            max_length_per_tag=settings.additional_max_length,
        )

    @model_validator(mode="after")
    def validate_non_empty_required(self) -> UserPreferences:
        if not self.location:
            raise ValueError("location must not be empty")
        if not self.cuisine:
            raise ValueError("cuisine must not be empty")
        return self


class RecommendationResult(BaseModel):
    rank: int
    restaurant: Restaurant
    explanation: str


class RecommendationResponse(BaseModel):
    summary: str | None = None
    recommendations: list[RecommendationResult]
    metadata: dict
