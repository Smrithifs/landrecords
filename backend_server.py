"""
Backend API Server for Land Records Scraper
Receives coordinates from frontend, resolves via Member 3 GIS, runs scrapers
"""

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel
import requests
import subprocess
import json
import os
from typing import Optional, Dict, Any
import asyncio
from datetime import datetime

app = FastAPI(title="Land Records API", version="1.0.0")

# CORS middleware for frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Configuration
MEMBER_3_URL = "http://localhost:8000"
LANDRECORDS_DIR = "/Users/smrithis/Desktop/landrecords"

class CoordinateRequest(BaseModel):
    latitude: float
    longitude: float

class ScraperResult(BaseModel):
    scraper_name: str
    status: str
    data: Optional[Dict[str, Any]] = None
    error: Optional[str] = None
    output_path: Optional[str] = None

@app.get("/")
async def root():
    return {
        "service": "Land Records API",
        "version": "1.0.0",
        "status": "running",
        "endpoints": {
            "health": "/health",
            "resolve_location": "/api/resolve-location",
            "run_scrapers": "/api/run-scrapers",
            "full_workflow": "/api/full-workflow"
        }
    }

@app.get("/health")
async def health():
    """Check if backend and Member 3 GIS are healthy"""
    try:
        member3_health = requests.get(f"{MEMBER_3_URL}/health", timeout=5)
        member3_status = member3_health.json().get("status", "unknown")
    except:
        member3_status = "unavailable"

    return {
        "backend": "healthy",
        "member3_gis": member3_status,
        "timestamp": datetime.now().isoformat()
    }

@app.post("/api/resolve-location")
async def resolve_location(coords: CoordinateRequest):
    """
    Resolve coordinates to administrative location using Member 3 GIS
    """
    try:
        # Check if Member 3 is running
        health = requests.get(f"{MEMBER_3_URL}/health", timeout=5)
        if health.status_code != 200:
            raise HTTPException(status_code=503, detail="Member 3 GIS service unavailable")

        # Call Member 3 location resolve endpoint
        location_response = requests.post(
            f"{MEMBER_3_URL}/api/location/resolve",
            json={
                "latitude": coords.latitude,
                "longitude": coords.longitude
            },
            timeout=10
        )

        if location_response.status_code != 200:
            raise HTTPException(
                status_code=500,
                detail=f"Member 3 location resolve failed: {location_response.text}"
            )

        location_data = location_response.json()

        # Call Member 3 survey number endpoint
        survey_response = requests.get(
            f"{MEMBER_3_URL}/api/gis/survey-number",
            params={
                "latitude": coords.latitude,
                "longitude": coords.longitude,
                "district": location_data.get("districtCode"),
                "taluk": location_data.get("talukCode"),
                "hobli": location_data.get("hobliCode"),
                "village": location_data.get("villageCode")
            },
            timeout=10
        )

        if survey_response.status_code != 200:
            raise HTTPException(
                status_code=500,
                detail=f"Member 3 survey lookup failed: {survey_response.text}"
            )

        survey_data = survey_response.json()

        # Get zone compliance
        zone_response = requests.get(
            f"{MEMBER_3_URL}/api/gis/zone-check",
            params={
                "latitude": coords.latitude,
                "longitude": coords.longitude
            },
            timeout=10
        )

        zone_data = zone_response.json() if zone_response.status_code == 200 else {}

        return {
            "success": True,
            "coordinates": {
                "latitude": coords.latitude,
                "longitude": coords.longitude
            },
            "location": location_data,
            "survey": survey_data,
            "zone": zone_data,
            "timestamp": datetime.now().isoformat()
        }

    except requests.exceptions.ConnectionError:
        raise HTTPException(status_code=503, detail="Cannot connect to Member 3 GIS service")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/run-scrapers")
async def run_scrapers(coords: CoordinateRequest):
    """
    Run all scrapers for given coordinates
    First resolves location via Member 3, then runs scrapers
    """
    try:
        # Step 1: Resolve location
        location_result = await resolve_location(coords)

        if not location_result["success"]:
            raise HTTPException(
                status_code=400,
                detail="Failed to resolve location for coordinates"
            )

        survey_data = location_result["survey"]
        location_data = location_result["location"]

        # Validate required fields
        if not survey_data.get("survey_no"):
            raise HTTPException(
                status_code=400,
                detail="Survey number not available for these coordinates"
            )

        if not location_data.get("village"):
            raise HTTPException(
                status_code=400,
                detail="Village not available for these coordinates"
            )

        # Extract Bhoomi-compatible values
        survey_no = survey_data["survey_no"]
        village = survey_data.get("village", location_data["village"])
        district = location_data.get("district", "BENGALURU")
        taluk = location_data.get("taluk", "ANEKAL")
        hobli = location_data.get("hobli", "SARJAPURA1")

        # Step 2: Run scrapers asynchronously
        results = []

        # Run Bhoomi Public with Gemini
        try:
            result = await run_scraper_async(
                "test_bhoomi_public_gemini.py",
                {
                    "district": district,
                    "taluk": taluk,
                    "hobli": hobli,
                    "village": village,
                    "survey_no": survey_no
                }
            )
            results.append(result)
        except Exception as e:
            results.append(ScraperResult(
                scraper_name="bhoomi_public_gemini",
                status="failed",
                error=str(e)
            ))

        # Run Mutation Status
        try:
            result = await run_scraper_async(
                "test_mutation_status_scraper.py",
                {
                    "district": district,
                    "taluk": taluk,
                    "hobli": hobli,
                    "village": village,
                    "survey_no": survey_no
                }
            )
            results.append(result)
        except Exception as e:
            results.append(ScraperResult(
                scraper_name="mutation_status",
                status="failed",
                error=str(e)
            ))

        return {
            "success": True,
            "coordinates": {
                "latitude": coords.latitude,
                "longitude": coords.longitude
            },
            "resolved_location": {
                "district": district,
                "taluk": taluk,
                "hobli": hobli,
                "village": village,
                "survey_no": survey_no
            },
            "scraper_results": [r.dict() for r in results],
            "timestamp": datetime.now().isoformat()
        }

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

async def run_scraper_async(script_name: str, params: Dict[str, str]) -> ScraperResult:
    """Run a scraper script asynchronously"""
    try:
        # For now, we'll use subprocess (can be improved to use direct imports)
        script_path = os.path.join(LANDRECORDS_DIR, script_name)

        if not os.path.exists(script_path):
            raise FileNotFoundError(f"Script not found: {script_path}")

        # Run the script
        process = await asyncio.create_subprocess_exec(
            "python3",
            script_path,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
            cwd=LANDRECORDS_DIR
        )

        stdout, stderr = await asyncio.wait_for(process.communicate(), timeout=120)

        if process.returncode != 0:
            error_msg = stderr.decode() if stderr else "Unknown error"
            raise Exception(f"Script failed with code {process.returncode}: {error_msg}")

        return ScraperResult(
            scraper_name=script_name.replace(".py", ""),
            status="success",
            data={"output": stdout.decode()[:1000]},  # Truncate for response
            output_path=f"logs/sarjapura/"
        )

    except asyncio.TimeoutError:
        raise Exception("Script timed out")
    except Exception as e:
        raise Exception(f"Failed to run scraper: {str(e)}")

@app.post("/api/full-workflow")
async def full_workflow(coords: CoordinateRequest):
    """
    Complete workflow: coordinates → GIS resolution → run scrapers → return results
    """
    try:
        # Step 1: Resolve location
        location_result = await resolve_location(coords)

        # Step 2: Run scrapers
        scraper_result = await run_scrapers(coords)

        return {
            "success": True,
            "workflow": "coordinates → GIS → scrapers",
            "input_coordinates": {
                "latitude": coords.latitude,
                "longitude": coords.longitude
            },
            "gis_resolution": location_result,
            "scraper_execution": scraper_result,
            "timestamp": datetime.now().isoformat()
        }

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)
