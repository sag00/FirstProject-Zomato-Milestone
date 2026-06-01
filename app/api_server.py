import sys
from pathlib import Path

# Add project root to sys.path to allow src imports
project_root = str(Path(__file__).resolve().parent.parent)
if project_root not in sys.path:
    sys.path.insert(0, project_root)

import logging
import os
from starlette.applications import Starlette
from starlette.responses import JSONResponse, HTMLResponse
from starlette.routing import Route
from starlette.middleware import Middleware
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.types import ASGIApp

from src.domain.models import UserPreferences
from src.services.recommendation_service import RecommendationService

logger = logging.getLogger(__name__)
logging.basicConfig(level=logging.INFO)

# Initialize recommendation service
service = RecommendationService()
# Ensure ingestion engine is initialized
try:
    _ = service.filter_engine
except Exception as exc:
    logger.error(f"Error loading filter engine on startup: {exc}")


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """Injects essential security headers for XSS, MIME Sniffing, and Clickjacking protection."""
    async def dispatch(self, request, call_next):
        response = await call_next(request)
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-XSS-Protection"] = "1; mode=block"
        return response


async def homepage(request):
    """Serves the main SPA index.html."""
    base_dir = os.path.dirname(os.path.abspath(__file__))
    index_path = os.path.join(base_dir, "index.html")
    try:
        with open(index_path, "r", encoding="utf-8") as f:
            html_content = f.read()
        return HTMLResponse(html_content)
    except FileNotFoundError:
        return HTMLResponse(
            "<h1>TasteFinder Client HTML not found</h1><p>Please ensure index.html exists in the app folder.</p>",
            status_code=404,
        )


async def get_options(request):
    """Exposes unique locations and cuisines for dropdown population."""
    try:
        restaurants = service.repository.get_all()
        unique_locations = sorted(list({r.location.title() for r in restaurants if r.location}))
        
        flat_cuisines = set()
        for r in restaurants:
            for c in r.cuisines:
                if c:
                    flat_cuisines.add(c.title())
        unique_cuisines = sorted(list(flat_cuisines))
        
        return JSONResponse({"locations": unique_locations, "cuisines": unique_cuisines})
    except Exception as exc:
        logger.error(f"Error compiling selection options: {exc}")
        # Return sensible defaults on failure
        return JSONResponse({
            "locations": ["Indiranagar", "Bellandur", "Btm", "Jayanagar", "Hsr"],
            "cuisines": ["Italian", "North Indian", "Chinese", "Biryani"]
        })


async def get_health(request):
    """Returns database health status and row count."""
    try:
        health = service.health_check()
        return JSONResponse(health)
    except Exception as e:
        logger.error(f"Failed to fetch health check: {e}")
        return JSONResponse({"datasetLoaded": False, "rowCount": 0, "error": str(e)}, status_code=500)


async def trigger_ingest(request):
    """Triggers data ingestion pipeline on demand."""
    try:
        result = service.ingest(force=True)
        return JSONResponse({"success": True, "result": result})
    except Exception as e:
        logger.error(f"Ingestion failed: {e}")
        return JSONResponse({"success": False, "error": str(e)}, status_code=500)


async def get_recommendations(request):
    """Processes search preferences and returns ranked recommendations with AI rationales."""
    try:
        body = await request.json()
        
        # Parse list or comma-separated string for additional options
        additional_raw = body.get("additional", [])
        if isinstance(additional_raw, str):
            additional = [t.strip() for t in additional_raw.split(",") if t.strip()]
        else:
            additional = [str(t).strip() for t in additional_raw if str(t).strip()]
            
        prefs = UserPreferences(
            location=body.get("location", ""),
            budget=body.get("budget", "medium"),
            cuisine=body.get("cuisine", ""),
            minRating=float(body.get("minRating", 4.0)),
            additional=additional,
            topK=int(body.get("topK", 5))
        )
    except Exception as exc:
        logger.warning(f"Validation failure for recommendations: {exc}")
        return JSONResponse({"error": f"Invalid search preferences: {exc}"}, status_code=400)

    try:
        response = service.get_recommendations(prefs)
        return JSONResponse(response.model_dump())
    except Exception as e:
        logger.error(f"Error serving recommendations: {e}")
        return JSONResponse({"error": "An internal server error occurred while ranking restaurants."}, status_code=500)


routes = [
    Route("/", homepage, methods=["GET"]),
    Route("/api/options", get_options, methods=["GET"]),
    Route("/api/health", get_health, methods=["GET"]),
    Route("/api/ingest", trigger_ingest, methods=["POST"]),
    Route("/api/recommend", get_recommendations, methods=["POST"]),
]

app = Starlette(
    debug=True,
    routes=routes,
    middleware=[Middleware(SecurityHeadersMiddleware)]
)

if __name__ == "__main__":
    import uvicorn
    # Restrict to localhost for testing security compliance
    uvicorn.run("app.api_server:app", host="127.0.0.1", port=8000, reload=True)
