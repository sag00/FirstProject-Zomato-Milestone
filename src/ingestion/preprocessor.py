from __future__ import annotations

import hashlib
import logging
import re
from typing import Any

import pandas as pd

from src.domain.location import normalize_location
from src.domain.models import BudgetTier, Restaurant
from src.ingestion.column_mapping import build_column_map, get_row_value

logger = logging.getLogger(__name__)

INVALID_RATINGS = frozenset({"new", "-", "none", "nan", ""})

class Preprocessor:
    """Transforms raw Zomato rows into canonical Restaurant records."""

    def __init__(
        self,
        budget_low_max: int = 500,
        budget_medium_max: int = 1500,
    ) -> None:
        self.budget_low_max = budget_low_max
        self.budget_medium_max = budget_medium_max
        self._column_map: dict[str, str | None] = {}
        self.stats: dict[str, int] = {}

    def preprocess(self, raw_df: pd.DataFrame) -> list[Restaurant]:
        self.stats = {
            "raw_rows": len(raw_df),
            "dropped_missing_critical": 0,
            "dropped_invalid_rating": 0,
            "dropped_empty_cuisines": 0,
            "duplicates_removed": 0,
        }

        if raw_df.empty:
            logger.warning("Preprocessor received empty dataframe")
            return []

        self._column_map = build_column_map(list(raw_df.columns))
        logger.debug("Column mapping: %s", self._column_map)

        records: list[dict[str, Any]] = []
        for row in raw_df.to_dict(orient="records"):
            parsed = self._parse_row(row)
            if parsed is not None:
                records.append(parsed)

        if not records:
            return []

        df = pd.DataFrame(records)
        before_dedup = len(df)
        df = df.sort_values("rating", ascending=False)
        df = df.drop_duplicates(subset=["name", "location"], keep="first")
        self.stats["duplicates_removed"] = before_dedup - len(df)

        df = self._assign_budget_tiers(df)
        restaurants = [self._to_restaurant(row) for row in df.to_dict(orient="records")]

        logger.info(
            "Preprocessed %d restaurants from %d raw rows (dropped=%d)",
            len(restaurants),
            self.stats["raw_rows"],
            self.stats["raw_rows"] - len(restaurants),
        )
        return restaurants

    def _parse_row(self, row: dict[str, Any]) -> dict[str, Any] | None:
        name = self._clean_str(get_row_value(row, self._column_map.get("name")))
        city = self._normalize_location(
            get_row_value(row, self._column_map.get("neighborhood"))
            or get_row_value(row, self._column_map.get("city"))
        )
        rating = parse_rating(get_row_value(row, self._column_map.get("rating_raw")))
        cuisines = parse_cuisines(get_row_value(row, self._column_map.get("cuisines_raw")))
        cost = parse_cost(get_row_value(row, self._column_map.get("cost_raw")))
        address = self._clean_str(get_row_value(row, self._column_map.get("address")))
        highlights = self._build_highlights(row)

        if not name or not city:
            self.stats["dropped_missing_critical"] += 1
            return None

        if rating is None:
            self.stats["dropped_invalid_rating"] += 1
            return None

        if not cuisines:
            self.stats["dropped_empty_cuisines"] += 1
            return None

        if cost is None:
            cost = 0

        stable_key = f"{name.lower()}|{city.lower()}"
        restaurant_id = hashlib.sha256(stable_key.encode()).hexdigest()[:16]

        return {
            "id": restaurant_id,
            "name": name,
            "location": city,
            "cuisines": cuisines,
            "rating": rating,
            "cost_for_two": cost,
            "budget_tier": BudgetTier.MEDIUM.value,
            "address": address,
            "highlights": highlights,
        }

    def _assign_budget_tiers(self, df: pd.DataFrame) -> pd.DataFrame:
        costs = df["cost_for_two"].replace(0, pd.NA).dropna()

        if len(costs) >= 3 and costs.nunique() > 1:
            low_cutoff = costs.quantile(0.33)
            medium_cutoff = costs.quantile(0.66)
        else:
            low_cutoff = self.budget_low_max
            medium_cutoff = self.budget_medium_max

        def tier_for_cost(cost: int) -> str:
            if cost <= 0:
                return BudgetTier.MEDIUM.value
            if cost <= low_cutoff:
                return BudgetTier.LOW.value
            if cost <= medium_cutoff:
                return BudgetTier.MEDIUM.value
            return BudgetTier.HIGH.value

        df = df.copy()
        df["budget_tier"] = df["cost_for_two"].apply(tier_for_cost)
        return df

    def _to_restaurant(self, row: dict[str, Any]) -> Restaurant:
        return Restaurant(
            id=row["id"],
            name=row["name"],
            location=row["location"],
            cuisines=row["cuisines"],
            rating=float(row["rating"]),
            cost_for_two=int(row["cost_for_two"]),
            budget_tier=BudgetTier(row["budget_tier"]),
            address=row.get("address"),
            highlights=row.get("highlights") or [],
        )

    @staticmethod
    def _clean_str(value: Any) -> str | None:
        if value is None or (isinstance(value, float) and pd.isna(value)):
            return None
        text = str(value).strip()
        return text or None

    def _normalize_location(self, value: Any) -> str | None:
        text = self._clean_str(value)
        if not text:
            return None
        return normalize_location(text) or None

    def _build_highlights(self, row: dict[str, Any]) -> list[str]:
        parts: list[str] = []
        for field in ("rest_type", "dish_liked", "listed_in_type"):
            raw = get_row_value(row, self._column_map.get(field))
            if raw is None or (isinstance(raw, float) and pd.isna(raw)):
                continue
            text = str(raw).strip()
            if text:
                parts.extend(parse_cuisines(text))

        seen: set[str] = set()
        highlights: list[str] = []
        for item in parts:
            key = item.lower()
            if key not in seen:
                seen.add(key)
                highlights.append(item.lower())
        return highlights[:20]


def parse_rating(value: Any) -> float | None:
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return None

    text = str(value).strip().lower()
    if text in INVALID_RATINGS:
        return None

    match = re.search(r"(\d+(?:\.\d+)?)", text)
    if not match:
        return None

    rating = float(match.group(1))
    if rating > 5 and rating <= 10:
        rating = rating / 2
    if 0 <= rating <= 5:
        return round(rating, 2)
    return None


def parse_cuisines(value: Any) -> list[str]:
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return []

    text = str(value).strip()
    if not text:
        return []

    parts = re.split(r"[,/|]", text)
    cuisines: list[str] = []
    seen: set[str] = set()
    for part in parts:
        cuisine = part.strip().lower()
        if cuisine and cuisine not in seen:
            seen.add(cuisine)
            cuisines.append(cuisine)
    return cuisines


def parse_cost(value: Any) -> int | None:
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return None

    if isinstance(value, (int, float)) and not pd.isna(value):
        return max(0, int(value))

    text = str(value).strip().lower()
    if not text or text in INVALID_RATINGS:
        return None

    digits = re.sub(r"[^\d]", "", text)
    if not digits:
        return None
    return int(digits)


def restaurants_to_dataframe(restaurants: list[Restaurant]) -> pd.DataFrame:
    rows = []
    for r in restaurants:
        rows.append(
            {
                "id": r.id,
                "name": r.name,
                "location": r.location,
                "cuisines": r.cuisines,
                "rating": r.rating,
                "cost_for_two": r.cost_for_two,
                "budget_tier": r.budget_tier.value,
                "address": r.address,
                "highlights": r.highlights,
                "schema_version": None,
            }
        )
    return pd.DataFrame(rows)


def dataframe_to_restaurants(df: pd.DataFrame) -> list[Restaurant]:
    restaurants: list[Restaurant] = []
    for row in df.to_dict(orient="records"):
        cuisines = row.get("cuisines")
        if cuisines is None or (isinstance(cuisines, float) and pd.isna(cuisines)):
            cuisines = []
        elif isinstance(cuisines, str):
            cuisines = parse_cuisines(cuisines)
        else:
            cuisines = list(cuisines)

        highlights = row.get("highlights")
        if highlights is None or (isinstance(highlights, float) and pd.isna(highlights)):
            highlights = []
        elif isinstance(highlights, str):
            highlights = parse_cuisines(highlights)
        else:
            highlights = list(highlights)

        restaurants.append(
            Restaurant(
                id=str(row["id"]),
                name=str(row["name"]),
                location=str(row["location"]),
                cuisines=list(cuisines),
                rating=float(row["rating"]),
                cost_for_two=int(row["cost_for_two"]),
                budget_tier=BudgetTier(str(row["budget_tier"])),
                address=row.get("address"),
                highlights=list(highlights),
            )
        )
    return restaurants
