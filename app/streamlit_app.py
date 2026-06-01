import sys
from pathlib import Path

# Add project root to sys.path to allow src imports when running streamlit directly
project_root = str(Path(__file__).resolve().parent.parent)
if project_root not in sys.path:
    sys.path.insert(0, project_root)

import logging
import time
import streamlit as st

# Set page configuration first
st.set_page_config(
    page_title="Zomato AI Restaurant Recommender",
    page_icon="🍽️",
    layout="wide",
    initial_sidebar_state="expanded",
)

from src.config import get_settings
from src.domain.models import UserPreferences
from src.services.recommendation_service import RecommendationService

logger = logging.getLogger(__name__)

# Initialize recommendation service
@st.cache_resource
def get_service():
    service = RecommendationService()
    # Eagerly load/ingest on startup if not already there
    try:
        _ = service.filter_engine
    except Exception as exc:
        logger.error(f"Error loading filter engine on startup: {exc}")
    return service

service = get_service()

# Inject modern, premium styling
st.markdown(
    """
    <style>
    /* Premium font family and custom palette */
    @import url('https://fonts.googleapis.com/css2?family=Outfit:wght@300;400;600;800&display=swap');
    
    html, body, [class*="css"] {
        font-family: 'Outfit', sans-serif;
    }
    
    /* Sleek gradient background for title banner */
    .banner {
        background: linear-gradient(135deg, #FF4B2B 0%, #FF416C 100%);
        padding: 2rem;
        border-radius: 12px;
        color: white;
        text-align: center;
        margin-bottom: 2rem;
        box-shadow: 0 4px 15px rgba(255, 75, 43, 0.2);
    }
    
    .banner h1 {
        font-weight: 800;
        font-size: 2.5rem;
        margin: 0;
        letter-spacing: -0.5px;
    }
    
    .banner p {
        font-weight: 300;
        font-size: 1.1rem;
        margin-top: 0.5rem;
        opacity: 0.9;
    }
    
    /* Restaurant card styling */
    .restaurant-card {
        background: #1e1e24;
        border: 1px solid #2d2d38;
        border-radius: 12px;
        padding: 1.5rem;
        margin-bottom: 1.5rem;
        box-shadow: 0 4px 6px rgba(0,0,0,0.15);
        transition: transform 0.2s, border-color 0.2s;
    }
    
    .restaurant-card:hover {
        transform: translateY(-2px);
        border-color: #ff4757;
    }
    
    /* Rank badges */
    .rank-badge {
        font-weight: 800;
        padding: 0.3rem 0.8rem;
        border-radius: 6px;
        font-size: 0.9rem;
        text-transform: uppercase;
        display: inline-block;
        margin-right: 0.5rem;
    }
    .rank-1 { background-color: #ffd700; color: #111; }
    .rank-2 { background-color: #c0c0c0; color: #111; }
    .rank-3 { background-color: #cd7f32; color: #111; }
    .rank-other { background-color: #ff4757; color: white; }
    
    /* Star rating badge */
    .rating-badge {
        background-color: #2ed573;
        color: white;
        padding: 0.2rem 0.5rem;
        border-radius: 4px;
        font-weight: 600;
        font-size: 0.9rem;
        display: inline-block;
    }
    
    /* Price / budget badge */
    .price-badge {
        background-color: #70a1ff;
        color: white;
        padding: 0.2rem 0.5rem;
        border-radius: 4px;
        font-weight: 600;
        font-size: 0.9rem;
        display: inline-block;
        margin-left: 0.5rem;
    }
    
    /* AI Explanation block */
    .ai-explanation {
        background-color: rgba(255, 71, 87, 0.08);
        border-left: 4px solid #ff4757;
        padding: 0.8rem 1rem;
        margin-top: 1rem;
        border-radius: 0 8px 8px 0;
        font-style: italic;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

# Custom header banner
st.markdown(
    """
    <div class="banner">
        <h1>🍽️ Zomato AI-Powered Recommender</h1>
        <p>Personalized restaurant recommendations powered by semantic reasoning and verified metadata</p>
    </div>
    """,
    unsafe_allow_html=True,
)

# Sidebar with health checks & configuration
st.sidebar.markdown("### 📊 System Dashboard")
try:
    health = service.health_check()
    if health["datasetLoaded"]:
        st.sidebar.success("✅ Dataset Loaded Successfully")
        st.sidebar.metric(label="Total Restaurants", value=f"{health['rowCount']:,}")
    else:
        st.sidebar.error("❌ Dataset Not Loaded")
        if st.sidebar.button("🛠️ Ingest Dataset Now"):
            with st.spinner("Ingesting dataset from Hugging Face..."):
                service.ingest(force=True)
                st.rerun()
except Exception as e:
    st.sidebar.error(f"Failed to fetch health check: {e}")

st.sidebar.markdown("---")
st.sidebar.markdown("### ⚙️ Engine Settings")
settings = get_settings()
st.sidebar.info(
    f"**LLM Provider:** `{settings.llm_provider}`\n\n"
    f"**LLM Model:** `{settings.llm_model}`\n\n"
    f"**Candidate Cap (L3):** `{settings.max_candidates}`"
)

# Fetch unique locations and cuisines from the repository dynamically
try:
    restaurants = service.repository.get_all()
    # Filter out empty strings/None
    unique_locations = sorted(list({r.location.title() for r in restaurants if r.location}))
    
    # Cuisines can be a flat list of items
    flat_cuisines = set()
    for r in restaurants:
        for c in r.cuisines:
            if c:
                flat_cuisines.add(c.title())
    unique_cuisines = sorted(list(flat_cuisines))
except Exception as exc:
    st.error(f"Error loading option dropdowns from cache: {exc}")
    unique_locations = ["Indiranagar", "Bellandur", "Btm", "Jayanagar", "Hsr"]
    unique_cuisines = ["Italian", "North Indian", "Chinese", "Biryani"]

# Form inputs
with st.form("preferences_form"):
    st.markdown("### 🔎 What are you craving today?")
    
    col1, col2, col3 = st.columns(3)
    with col1:
        location = st.selectbox(
            "Select Location",
            options=unique_locations,
            index=unique_locations.index("Indiranagar") if "Indiranagar" in unique_locations else 0,
        )
    with col2:
        cuisine = st.selectbox(
            "Select Cuisine",
            options=unique_cuisines,
            index=unique_cuisines.index("Italian") if "Italian" in unique_cuisines else 0,
        )
    with col3:
        budget = st.selectbox(
            "Budget Preference",
            options=["low", "medium", "high"],
            format_func=lambda x: f"{x.capitalize()} (Low cost)" if x == "low" else (f"{x.capitalize()} (Moderate cost)" if x == "medium" else f"{x.capitalize()} (Premium dining)"),
            index=1,
        )

    col4, col5 = st.columns(2)
    with col4:
        min_rating = st.slider(
            "Minimum Restaurant Rating",
            min_value=0.0,
            max_value=5.0,
            value=4.0,
            step=0.1,
            format="★ %.1f",
        )
    with col5:
        top_k = st.slider(
            "Number of Recommendations",
            min_value=1,
            max_value=15,
            value=5,
            step=1,
        )

    additional_text = st.text_input(
        "Additional Request / Vibe Keywords (comma-separated)",
        placeholder="family-friendly, rooftop seating, quick service, quiet, dessert",
    )

    submit = st.form_submit_button("✨ Find My Recommendations", use_container_width=True)

if submit:
    # Process additional tags
    additional_tags = [t.strip() for t in additional_text.split(",") if t.strip()]

    # Validate inputs through UserPreferences model
    try:
        prefs = UserPreferences(
            location=location,
            budget=budget,
            cuisine=cuisine,
            minRating=min_rating,
            additional=additional_tags,
            topK=top_k,
        )
    except Exception as exc:
        st.error(f"Invalid parameters: {exc}")
        st.stop()

    st.markdown("---")
    
    # Retrieve recommendations
    with st.spinner("🧠 LLM is reasoning about the choices..."):
        t_start = time.perf_counter()
        response = service.get_recommendations(prefs)
        t_duration = time.perf_counter() - t_start

    # Render results
    if not response.recommendations:
        st.warning("⚠️ No restaurants matched your criteria. Try widening your rating or budget filters.")
    else:
        # Warning if AI fallback was used
        if not response.metadata.get("llmUsed", False):
            st.warning(
                "⚠️ Our AI service was unreachable. Recommendations are served from "
                "our standard rating-sorted backup database."
            )

        # Overview AI Summary
        if response.summary:
            st.markdown(f"#### 💡 Recommendation Summary")
            st.info(response.summary)

        # Render cards
        st.markdown("### 📋 Ranked Matches")
        for rec in response.recommendations:
            r = rec.restaurant
            
            # Rank badge styling class
            rank_class = "rank-other"
            if rec.rank == 1:
                rank_class = "rank-1"
            elif rec.rank == 2:
                rank_class = "rank-2"
            elif rec.rank == 3:
                rank_class = "rank-3"
            
            badge_html = f'<span class="rank-badge {rank_class}">Rank #{rec.rank}</span>'
            rating_html = f'<span class="rating-badge">★ {r.rating:.1f}</span>'
            cost_html = f'<span class="price-badge">Est: ₹{r.cost_for_two} for two</span>'

            card_html = f"""
            <div class="restaurant-card">
                <div style="display: flex; align-items: center; justify-content: space-between; flex-wrap: wrap;">
                    <div style="display: flex; align-items: center; gap: 0.5rem; flex-wrap: wrap;">
                        {badge_html}
                        <strong style="font-size: 1.3rem; color: #f1f2f6;">{r.name}</strong>
                        {rating_html}
                        {cost_html}
                    </div>
                    <div style="font-size: 0.95rem; color: #a4b0be; font-weight: 600;">
                        📍 {r.location.title()}
                    </div>
                </div>
                <div style="margin-top: 0.5rem; font-size: 0.9rem; color: #747d8c;">
                    <strong>Cuisines:</strong> {", ".join(r.cuisines).title()} | 
                    <strong>Highlights:</strong> {", ".join(r.highlights).capitalize()}
                </div>
                {f'<div style="margin-top: 0.3rem; font-size: 0.85rem; color: #a4b0be;">📍 <em>{r.address}</em></div>' if r.address else ''}
                <div class="ai-explanation">
                    <strong>AI Rationale:</strong> {rec.explanation}
                </div>
            </div>
            """
            st.markdown(card_html, unsafe_allow_html=True)
            
        # Timing / efficiency metrics
        st.markdown(
            f"<div style='text-align: right; font-size: 0.8rem; color: #747d8c; margin-top: 2rem;'>"
            f"Orchestration completed in {t_duration:.2f}s | "
            f"Database Filter matches: {response.metadata.get('candidateCount', 0)}"
            f"</div>",
            unsafe_allow_html=True
        )
