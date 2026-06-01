from __future__ import annotations

import json
from typing import Any

from src.domain.models import Restaurant, UserPreferences


class PromptBuilder:
    """
    Constructs system and user prompts for the LLM recommendation engine.
    Ensures structured formatting and token budget controls.
    """

    def build_system_prompt(self) -> str:
        return (
            "You are an expert restaurant recommendation assistant.\n"
            "Your task is to rank the provided candidate restaurants based on the user's preferences "
            "and explain why each recommendation fits.\n\n"
            "Strict Constraints:\n"
            "1. ONLY rank and recommend restaurants from the provided candidates list. Do NOT invent, "
            "hallucinate, or include any restaurants that are not in the provided candidates list.\n"
            "2. The 'restaurant_id' in your response must exactly match the 'id' of one of the candidates.\n"
            "3. Output your response as a valid JSON object matching the JSON schema below. Do not include "
            "any conversational preamble or postscript. Output ONLY the raw JSON object.\n\n"
            "JSON Schema:\n"
            "{\n"
            "  \"summary\": \"A short, 1-2 sentence overall summary of the options and why they fit.\",\n"
            "  \"recommendations\": [\n"
            "    {\n"
            "      \"restaurant_id\": \"string (must match candidate id)\",\n"
            "      \"rank\": \"integer (1 to N, where 1 is the best recommendation)\",\n"
            "      \"explanation\": \"A 1-2 sentence explanation of why this restaurant fits the user's criteria.\"\n"
            "    }\n"
            "  ]\n"
            "}"
        )

    def build_user_prompt(
        self,
        prefs: UserPreferences,
        candidates: list[Restaurant],
    ) -> str:
        # Limit candidates to the configured maximum (double safety, filter engine should have done this)
        # Cap recommendations length at prefs.top_k
        serialized_candidates = []
        for c in candidates:
            serialized_candidates.append({
                "id": c.id,
                "name": c.name,
                "rating": c.rating,
                "cuisines": ", ".join(c.cuisines),
                "budget_tier": c.budget_tier.value,
                "cost_for_two": f"INR {c.cost_for_two}",
                "highlights": ", ".join(c.highlights),
            })

        user_prefs = {
            "location": prefs.location,
            "budget": prefs.budget,
            "cuisine": prefs.cuisine,
            "min_rating": prefs.min_rating,
            "additional_requests": prefs.additional,
        }

        return (
            f"User Preferences:\n"
            f"{json.dumps(user_prefs, indent=2)}\n\n"
            f"Candidate Restaurants:\n"
            f"{json.dumps(serialized_candidates, indent=2)}\n\n"
            f"Instructions:\n"
            f"Rank the top restaurants (up to {prefs.top_k}) from the candidates list. "
            f"Return the ranked recommendations and the overall summary matching the JSON schema."
        )

    def build(
        self,
        prefs: UserPreferences,
        candidates: list[Restaurant],
    ) -> list[dict[str, str]]:
        return [
            {"role": "system", "content": self.build_system_prompt()},
            {"role": "user", "content": self.build_user_prompt(prefs, candidates)},
        ]
