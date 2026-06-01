from __future__ import annotations

import json
import logging
import re
from pydantic import BaseModel, Field, ValidationError

from src.domain.models import RecommendationResult, Restaurant

logger = logging.getLogger(__name__)


class LLMRecommendationItem(BaseModel):
    restaurant_id: str
    rank: int = Field(ge=1)
    explanation: str


class LLMRecommendationResponse(BaseModel):
    summary: str | None = None
    recommendations: list[LLMRecommendationItem]


class LLMResponseParser:
    """
    Parses, validates, and grounds the JSON response from the LLM.
    """

    def parse(
        self,
        raw_content: str,
        candidates: list[Restaurant],
    ) -> tuple[list[RecommendationResult], str | None]:
        """
        Parses LLM output, performs grounding check against candidates,
        and returns a list of RecommendationResult and an optional summary.
        """
        cleaned = self._clean_raw_content(raw_content)

        try:
            parsed_data = json.loads(cleaned)
            
            # Remove any null or invalid entries from recommendations list before Pydantic validation
            if isinstance(parsed_data, dict) and "recommendations" in parsed_data:
                recs = parsed_data["recommendations"]
                if isinstance(recs, list):
                    parsed_data["recommendations"] = [
                        item
                        for item in recs
                        if isinstance(item, dict)
                        and item.get("restaurant_id") is not None
                        and item.get("rank") is not None
                        and item.get("explanation") is not None
                    ]
            
            response_model = LLMRecommendationResponse.model_validate(parsed_data)
        except (json.JSONDecodeError, ValidationError) as exc:
            logger.error(f"Failed to parse or validate LLM response. Raw: {raw_content}. Error: {exc}")
            raise ValueError(f"LLM response parsing or validation failed: {exc}") from exc

        # Create candidate map for fast lookup and grounding
        candidate_map = {c.id: c for c in candidates}
        recommendations: list[RecommendationResult] = []
        seen_ids: set[str] = set()

        # Grounding: filter out invalid restaurant IDs and deduplicate
        for item in response_model.recommendations:
            res_id = str(item.restaurant_id).strip()
            if res_id not in candidate_map:
                logger.warning(
                    f"Grounding violation: LLM recommended restaurant_id '{res_id}' "
                    f"which is not in the candidate list. Ignoring."
                )
                continue

            if res_id in seen_ids:
                logger.warning(
                    f"Duplicate recommendation: restaurant_id '{res_id}' was recommended "
                    f"multiple times. Keeping the first occurrence."
                )
                continue

            seen_ids.add(res_id)
            restaurant = candidate_map[res_id]
            recommendations.append(
                RecommendationResult(
                    rank=item.rank,
                    restaurant=restaurant,
                    explanation=item.explanation.strip(),
                )
            )

        # Sort recommendations by rank ascending
        recommendations.sort(key=lambda r: r.rank)

        # Re-assign sequential ranks in case filtering left gaps
        for idx, rec in enumerate(recommendations, start=1):
            rec.rank = idx

        return recommendations, response_model.summary

    def _clean_raw_content(self, raw_content: str) -> str:
        """Strips markdown code fences (e.g. ```json ... ```) from LLM output."""
        content = raw_content.strip()

        # Regex to strip ```json ... ``` or ``` ... ```
        pattern = r"^```(?:json)?\s*(.*?)\s*```$"
        match = re.match(pattern, content, re.DOTALL | re.IGNORECASE)
        if match:
            content = match.group(1).strip()

        return content
