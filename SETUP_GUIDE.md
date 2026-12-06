# Karnataka Land Records GIS Scraper - Full Setup Guide

## 🏗️ Architecture Overview

```
Frontend (Map Interface)
    ↓ (User clicks map → coordinates)
Backend API Server (Port 5000)
    ↓ (Coordinates → Member 3 GIS)
Member 3 GIS Service (Port 8000)
    ↓ (Returns: district, taluk, hobli, village, survey_no)
Backend API Server
    ↓ (Triggers scrapers with resolved values)
Land Records Scrapers
    ↓ (RTC, Mutations, High Court, eSwathu, etc.)
Results Display
```

## 📋 Prerequisites

1. **Python 3.11+** installed
2. **PostgreSQL/PostGIS** (for Member 3 GIS)
3. **Docker** (for running PostgreSQL/PostGIS)
4. **Member 3 GIS** repository: `/Users/smrithis/Downloads/RIBIL-Member-3`

## 🚀 Step-by-Step Setup

### Step 1: Install Backend Dependencies

```bash
cd /Users/smrithis/Desktop/landrecords
pip3 install -r backend_requirements.txt
```

### Step 2: Start Member 3 GIS Service

**Terminal 1:**
```bash
cd /Users/smrithis/Downloads/RIBIL-Member-3
source venv/bin/activate

# Start PostgreSQL/PostGIS (if using Docker)
docker-compose up -d

# Start Member 3 GIS service
python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Wait for: `INFO: Uvicorn running on http://0.0.0.0:8000`

### Step 3: Start Backend API Server

**Terminal 2:**
```bash
cd /Users/smrithis/Desktop/landrecords
python3 backend_server.py
```

Wait for: `INFO: Uvicorn running on http://0.0.0.0:5000`

### Step 4: Open Frontend

**Option A: With Google Maps (requires API key)**
```bash
cd /Users/smrithis/Desktop/landrecords/frontend
# Edit index.html and replace YOUR_API_KEY with your Google Maps API key
open index.html
```

**Option B: With Leaflet (free, no API key required)**
```bash
cd /Users/smrithis/Desktop/landrecords/frontend
open index_leaflet.html
```

## 🧪 Testing the Workflow

### Test 1: Backend Health Check

```bash
curl http://localhost:5000/health
```

Expected response:
```json
{
  "backend": "healthy",
  "member3_gis": "healthy",
  "timestamp": "2024-01-15T..."
}
```

### Test 2: Manual API Call

```bash
curl -X POST http://localhost:5000/api/resolve-location \
  -H "Content-Type: application/json" \
  -d '{"latitude": 12.847859, "longitude": 77.780424}'
```

### Test 3: Full Workflow via Frontend

1. Open the frontend in your browser
2. Click anywhere on the map in Karnataka
3. Click "Run Full Workflow"
4. Watch the results appear in the sidebar

## 📡 API Endpoints

### GET `/`
Backend service information

### GET `/health`
Health check for backend and Member 3 GIS

### POST `/api/resolve-location`
Resolve coordinates to administrative location

**Request:**
```json
{
  "latitude": 12.847859,
  "longitude": 77.780424
}
```

**Response:**
```json
{
  "success": true,
  "coordinates": {...},
  "location": {
    "district": "BENGALURU",
    "taluk": "ANEKAL",
    "hobli": "SARJAPURA1",
    "village": "SARJAPURA"
  },
  "survey": {
    "survey_no": "410",
    "village": "SARJAPURA"
  },
  "zone": {...}
}
```

### POST `/api/run-scrapers`
Run scrapers for given coordinates

### POST `/api/full-workflow`
Complete workflow: coordinates → GIS → scrapers

## 🎯 How It Works

1. **User clicks on map** → Frontend captures lat/lng
2. **Frontend sends coordinates** → Backend API (port 5000)
3. **Backend calls Member 3 GIS** → Resolves location and survey number
4. **Backend validates data** → Ensures all required fields present
5. **Backend triggers scrapers** → Runs Bhoomi, Mutation Status, etc.
6. **Results returned** → Frontend displays in sidebar

## 📁 File Structure

```
landrecords/
├── backend_server.py              # FastAPI backend
├── backend_requirements.txt        # Backend dependencies
├── frontend/
│   ├── index.html                  # Google Maps version (needs API key)
│   └── index_leaflet.html          # Leaflet version (free)
├── scrapers/                       # All scraper scripts
├── logs/sarjapura/                 # Output folder
└── SETUP_GUIDE.md                  # This file
```

## 🔧 Troubleshooting

### Member 3 GIS not running
```bash
# Check if PostgreSQL is running
docker-compose ps

# Check Member 3 logs
# Look for "Connection refused" errors
```

### Backend can't connect to Member 3
```bash
# Verify Member 3 is on port 8000
curl http://localhost:8000/health

# Check backend_server.py for correct URL
MEMBER_3_URL = "http://localhost:8000"
```

### Frontend can't connect to backend
```bash
# Check CORS settings in backend_server.py
# Should allow all origins for development
```

### Scraper execution fails
```bash
# Check if scraper scripts exist
ls -la /Users/smrithis/Desktop/landrecords/test_*.py

# Check permissions
chmod +x /Users/smrithis/Desktop/landrecords/*.py
```

## 🎨 Customization

### Change Backend Port
Edit `backend_server.py`:
```python
uvicorn.run(app, host="0.0.0.0", port=YOUR_PORT)
```

### Change Member 3 URL
Edit `backend_server.py`:
```python
MEMBER_3_URL = "http://YOUR_MEMBER_3_URL:PORT"
```

### Add More Scrapers
Edit `backend_server.py` in the `run_scrapers` function:
```python
# Add your scraper
result = await run_scraper_async(
    "your_scraper.py",
    params
)
results.append(result)
```

## 📊 Output Locations

All scraper outputs are saved to:
```
/Users/smrithis/Desktop/landrecords/logs/sarjapura/
├── bhoomi_public/
├── mutations/
├── highcourt/
├── eswathu_ekatha/
└── gemini_extraction/
```

## 🔐 Security Notes

- For production, use proper authentication
- Restrict CORS to specific domains
- Add rate limiting
- Use environment variables for sensitive data
- Don't expose Member 3 GIS directly to internet

## 🚀 Production Deployment

1. Use Gunicorn or Uvicorn with workers
2. Add Nginx as reverse proxy
3. Enable HTTPS
4. Add monitoring and logging
5. Use environment-specific configuration
6. Add database backups for Member 3 GIS

## 📞 Support

For issues with:
- **Member 3 GIS**: Check `/Users/smrithis/Downloads/RIBIL-Member-3`
- **Scrapers**: Check scraper-specific documentation
- **Backend/Frontend**: Check this guide and error logs
