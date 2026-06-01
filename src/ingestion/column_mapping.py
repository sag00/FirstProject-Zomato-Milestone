"""
Column mapping for Zomato Hugging Face datasets.

Standard Zomato CSV schema (ManikaSaini/zomato-restaurant-recommendation):
  - name
  - rate                          -> rating (e.g. "4.1/5", "NEW", "-")
  - cuisines                      -> comma-separated cuisines
  - approx_cost(for two people)   -> cost_for_two
  - listed_in(city)               -> city-level location (Delhi, Bangalore, etc.)
  - location                      -> neighborhood (fallback if city missing)
  - address
  - rest_type, dish_liked, listed_in(type) -> optional highlights
"""

from __future__ import annotations

import re
from typing import Any

# Aliases tried in order for each canonical field.
COLUMN_ALIASES: dict[str, list[str]] = {
    "name": ["name", "restaurant_name", "Restaurant Name"],
    "rating_raw": ["rate", "rating", "aggregate_rating", "Ratings"],
    "cuisines_raw": ["cuisines", "Cuisines", "cuisine"],
    "cost_raw": [
        "approx_cost(for two people)",
        "approx_cost_for_two_people",
        "approx_cost",
        "cost_for_two",
        "Cost",
        "average_cost_for_two",
    ],
    "city": ["listed_in(city)", "listed_in_city", "city", "City"],
    "neighborhood": ["location", "locality", "neighbourhood"],
    "address": ["address", "Address"],
    "rest_type": ["rest_type", "Rest_Type", "restaurant_type"],
    "dish_liked": ["dish_liked", "dishes_liked"],
    "listed_in_type": ["listed_in(type)", "listed_in_type", "Type"],
}


def normalize_column_name(name: str) -> str:
    return re.sub(r"[\s_\-]+", "", name.lower())


def resolve_column(df_columns: list[str], aliases: list[str]) -> str | None:
    normalized = {normalize_column_name(col): col for col in df_columns}
    for alias in aliases:
        key = normalize_column_name(alias)
        if key in normalized:
            return normalized[key]
    return None


def build_column_map(columns: list[str]) -> dict[str, str | None]:
    return {
        field: resolve_column(columns, aliases)
        for field, aliases in COLUMN_ALIASES.items()
    }


def get_row_value(row: dict[str, Any], column: str | None) -> Any:
    if column is None:
        return None
    return row.get(column)
