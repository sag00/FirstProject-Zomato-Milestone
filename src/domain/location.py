"""Location normalization shared by ingestion and filtering."""

LOCATION_ALIASES: dict[str, str] = {
    "new delhi": "delhi",
    "delhi ncr": "delhi",
    "bengaluru": "bangalore",
    "bangaluru": "bangalore",
    "gurugram": "gurgaon",
    "gurgaon": "gurgaon",
}


def normalize_location(value: str | None) -> str:
    """Normalize city/location for consistent matching."""
    if not value:
        return ""
    text = value.strip().lower()
    return LOCATION_ALIASES.get(text, text)
