"""
HomeLift Market Performance Map
================================
Deployed at: performance.homelift.online

URLs:
- Brian (Columbus): https://performance.homelift.online/?city=Columbus&state=OH
- Colorado: https://performance.homelift.online/?city=Colorado%20Springs&state=CO
"""

import os
from typing import Dict, Any, List, Optional
from pathlib import Path

from fastapi import FastAPI, Request, Query
from fastapi.responses import HTMLResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware

# Supabase
try:
    from supabase import create_client, Client
    SUPABASE_AVAILABLE = True
except ImportError:
    SUPABASE_AVAILABLE = False
    print("Warning: supabase-py not installed. Using mock data.")

app = FastAPI(
    title="HomeLift Market Performance",
    version="1.0.0",
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Supabase client
supabase: Optional[Client] = None
if SUPABASE_AVAILABLE:
    supabase_url = os.getenv("SUPABASE_URL", os.getenv("NEXT_PUBLIC_SUPABASE_URL", ""))
    supabase_key = os.getenv("SUPABASE_KEY", os.getenv("SUPABASE_SERVICE_KEY", ""))
    if supabase_url and supabase_key:
        supabase = create_client(supabase_url, supabase_key)


# Static files
BASE_DIR = Path(__file__).resolve().parent
static_dir = BASE_DIR / "static"
if static_dir.exists():
    app.mount("/static", StaticFiles(directory=str(static_dir)), name="static")


@app.get("/", response_class=HTMLResponse)
async def home(request: Request):
    """Serve the market performance map"""
    html_path = BASE_DIR / "static" / "index.html"
    if html_path.exists():
        return FileResponse(html_path)
    return HTMLResponse("<h1>HomeLift Market Performance - Setup static/index.html</h1>")


@app.get("/api/heat-map/performance")
async def get_performance(
    city: str = Query("Columbus", description="City name"),
    state: str = Query("OH", description="State code (2 letters)")
) -> List[Dict[str, Any]]:
    """
    Get market performance data for ZIP codes in a city.

    Example:
    - /api/heat-map/performance?city=Columbus&state=OH
    - /api/heat-map/performance?city=Colorado%20Springs&state=CO
    """
    if supabase:
        try:
            response = supabase.table("heat_map_performance") \
                .select("*") \
                .eq("city", city) \
                .eq("state", state) \
                .order("market_heat_score", desc=True) \
                .execute()

            data = response.data or []

            return [
                {
                    "zip": row.get("zip_code"),
                    "location": row.get("location"),
                    "heat_score": row.get("market_heat_score"),
                    "label": row.get("performance_label"),
                    "active_listings": row.get("active_listings"),
                    "avg_days_on_market": row.get("avg_days_on_market"),
                    "listing_velocity": row.get("listing_velocity"),
                    "median_price": row.get("median_price"),
                    "price_trend_6mo": row.get("price_trend_6mo"),
                    "total_leads_assigned": row.get("total_leads_assigned"),
                    "total_closed": row.get("total_closed"),
                    "conversion_rate": row.get("conversion_rate"),
                    "avg_days_to_close": row.get("avg_days_to_close"),
                    "active_agents": row.get("active_agents"),
                }
                for row in data
            ]
        except Exception as e:
            print(f"Supabase error: {e}")
            # Fall through to mock data

    # Mock data for demo/testing
    return generate_mock_data(city, state)


def generate_mock_data(city: str, state: str) -> List[Dict[str, Any]]:
    """Generate realistic mock performance data for any city"""
    import random

    # ZIP code ranges by state
    zip_ranges = {
        "OH": (43000, 43299),
        "CO": (80900, 80999),
        "TX": (75000, 75299),
        "TN": (37000, 37299),
        "NC": (27000, 27299),
        "GA": (30000, 30399),
        "FL": (32000, 32399),
        "CA": (90000, 90399),
        "NY": (10000, 10299),
    }

    start, end = zip_ranges.get(state, (10000, 10099))

    # Generate 30-50 ZIP codes
    num_zips = random.randint(30, 50)
    zips = random.sample(range(start, end), min(num_zips, end - start))

    neighborhoods = [
        "Downtown", "Midtown", "Old Town", "University District", "Arts District",
        "Historic District", "Riverside", "Highlands", "North End", "South Side",
        "West Village", "East End", "Garden District", "Capitol Hill", "Park Place",
        "Lakeside", "Mountain View", "Valley View", "Forest Hills", "Meadowbrook"
    ]

    labels = ["hot", "warm", "cool", "cold"]

    data = []
    for i, zip_code in enumerate(sorted(zips)):
        heat_score = random.randint(25, 95)

        def get_label(score):
            if score >= 75: return "hot"
            if score >= 55: return "warm"
            if score >= 40: return "cool"
            return "cold"

        active_listings = random.randint(5, 60)
        total_leads = random.randint(10, 50)
        total_closed = random.randint(0, int(total_leads * 0.45))

        data.append({
            "zip": str(zip_code),
            "location": f"{random.choice(neighborhoods)}, {city}",
            "heat_score": heat_score,
            "label": get_label(heat_score),
            "active_listings": active_listings,
            "avg_days_on_market": random.randint(12, 55),
            "listing_velocity": round(active_listings / random.randint(15, 35), 2),
            "median_price": random.randint(180000, 650000),
            "price_trend_6mo": round(random.uniform(-2, 12), 1),
            "total_leads_assigned": total_leads,
            "total_closed": total_closed,
            "conversion_rate": round(total_closed / total_leads if total_leads > 0 else 0, 2),
            "avg_days_to_close": random.randint(22, 60),
            "active_agents": random.randint(1, 15),
        })

    return sorted(data, key=lambda x: x["heat_score"], reverse=True)


@app.get("/healthz")
async def health():
    return {
        "status": "ok",
        "service": "homelift-performance-map",
        "supabase": "connected" if supabase else "mock_data",
    }


if __name__ == "__main__":
    import uvicorn
    port = int(os.getenv("PORT", "8000"))
    uvicorn.run("main:app", host="0.0.0.0", port=port, reload=True)
