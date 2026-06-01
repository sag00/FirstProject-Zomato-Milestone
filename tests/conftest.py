import pytest

from src.ingestion.preprocessor import Preprocessor


@pytest.fixture
def sample_raw_rows() -> list[dict]:
    """Minimal rows matching standard Zomato CSV column names."""
    return [
        {
            "name": "Truffles",
            "rate": "4.4/5",
            "cuisines": "Italian, Cafe, Continental",
            "approx_cost(for two people)": "1500",
            "listed_in(city)": "Bangalore",
            "location": "St. Marks Road",
            "address": "St. Marks Road, Bangalore",
            "rest_type": "Casual Dining, Cafe",
            "dish_liked": "Pasta, Pizza",
            "listed_in(type)": "Buffet, Dining",
        },
        {
            "name": "Meghana Foods",
            "rate": "4.3/5",
            "cuisines": "Biryani, Andhra",
            "approx_cost(for two people)": "700",
            "listed_in(city)": "Bangalore",
            "location": "Indiranagar",
            "address": "Indiranagar, Bangalore",
            "rest_type": "Quick Bites",
            "dish_liked": "Biryani",
            "listed_in(type)": "Delivery",
        },
        {
            "name": "Karim's",
            "rate": "4.0/5",
            "cuisines": "Mughlai, North Indian",
            "approx_cost(for two people)": "800",
            "listed_in(city)": "New Delhi",
            "location": "Jama Masjid",
            "address": "Jama Masjid, Delhi",
            "rest_type": "Casual Dining",
            "dish_liked": "Mutton Korma",
            "listed_in(type)": "Dine-out",
        },
        {
            "name": "Invalid Place",
            "rate": "NEW",
            "cuisines": "Cafe",
            "approx_cost(for two people)": "300",
            "listed_in(city)": "Bangalore",
            "location": "BTM",
        },
        {
            "name": "Truffles",
            "rate": "4.1/5",
            "cuisines": "Italian, Cafe",
            "approx_cost(for two people)": "1400",
            "listed_in(city)": "Bangalore",
            "location": "St. Marks Road",
        },
    ]


@pytest.fixture
def preprocessor() -> Preprocessor:
    return Preprocessor(budget_low_max=500, budget_medium_max=1500)
