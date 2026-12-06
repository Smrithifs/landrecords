# Land Records Scraper — Karnataka

A collection of scrapers and a small web app for pulling land-record data from
Karnataka government portals (Bhoomi, Kaveri, eSwathu ekatha, Karnataka High
Court, eCourts, BBMP, BESCOM, BWSSB) plus a GIS-backed "click the map, get the
records" workflow.

## What it does

- **Bhoomi RTC (public)** — fetches the Record of Rights, Tenancy & Crops (RTC)
  document for a survey number and saves it as an image.
- **Bhoomi mutations** — lists mutation (transfer of ownership) records for a
  survey number, previews each entry, and extracts owner names.
- **Mutation status** — checks the status of pending mutations.
- **eSwathu ekatha** — searches eSwathu by owner name and drafts ekatha (khata)
  records.
- **Karnataka High Court party search** — searches the Karnataka HC case menu
  (WP, CP.KLRA, LRRP, RFA, RSA, CRP, WA) by party/owner name.
- **eCourts** — legal case lookup on the national eCourts portal.
- **BBMP / BESCOM / BWSSB** — property tax, electricity connection and water
  connection lookups.
- **Full-stack app** — a Leaflet/Google-Maps frontend where you click a point
  on the map; a FastAPI backend resolves coordinates → district/taluk/hobli/
  village/survey number via the Member 3 GIS service, then runs the scrapers
  and displays results in the sidebar.

## Prerequisites

- Python 3.11+
- Playwright browsers (`playwright install chromium`)
- For the full-stack workflow: PostgreSQL/PostGIS + the Member 3 GIS service
  (see `SETUP_GUIDE.md`)
- Optional API keys in `.env` (see below)

## Setup

```bash
cd landrecords
python3 -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
playwright install chromium

# Backend API only needs:
pip install -r backend_requirements.txt
```

Create `.env` from the example:

```bash
cp .env.example .env
```

`.env` supports:

| Variable | Used for |
|---|---|
| `BHOOMI_USERNAME` / `BHOOMI_PASSWORD` | Authenticated Bhoomi scraping |
| `KAVERI_USERNAME` / `KAVERI_PASSWORD` | Authenticated Kaveri scraping |
| `GEMINI_API_KEY` | Gemini-based extraction of scraped documents |

## Running the scrapers individually

All runners live in the repo root and write output under `logs/`.

### Bhoomi public mutation (any district/taluk/hobli/village/survey)

```bash
# default demo: BENGALURU / BANGALORE-NORTH / DASANAPURA1 / ADAKAMARANAHALLI / survey 3
python3 run_mutation_any.py

# custom location
python3 run_mutation_any.py \
    --district BENGALURU \
    --taluk BANGALORE-SOUTH \
    --hobli JAYANAGARA \
    --village JAYANAGARA \
    --survey 12

python3 run_mutation_any.py --survey 5 --limit 5 --headless
```

### eSwathu ekatha (owner-name based)

```bash
python3 run_eswathu_ekatha.py --dry-run          # see the plan first
python3 run_eswathu_ekatha.py --max-searches 1   # run one search
python3 run_eswathu_ekatha.py --owner "Gali Hanumayya"
```

### Karnataka High Court party search

```bash
python3 run_highcourt_party.py --dry-run          # print the search plan
python3 run_highcourt_party.py --max-searches 10  # 10 searches
python3 run_highcourt_party.py --case-type WP     # only WP cases
```

> The HC scraper opens a visible Chrome window — you type the captcha and click
> submit yourself (or use `--captcha-mode terminal`).

### Other scripts

| Script | Purpose |
|---|---|
| `run_mutation_quicktest.py` | Quick mutation-scraper test |
| `test_public_mutation_scraper.py` | Test the public mutation scraper |
| `test_mutation_status_scraper.py` | Test mutation status scraper |
| `test_bhoomi_public_gemini.py` | Gemini extraction test |
| `test_ecourts_scraper.py` | eCourts test |
| `demo_all_scrapers.py` | Demo all scrapers |
| `extract_with_gemini.py` | Extract text from saved screenshots via Gemini |
| `extract_owner_names.py` / `combine_extraction_results.py` | Owner-name extraction pipeline |

## Running the full stack (map → records)

See `SETUP_GUIDE.md` for the detailed guide. In short:

```bash
# Terminal 1 — Member 3 GIS (coordinate → survey number resolver)
cd /path/to/RIBIL-Member-3
source venv/bin/activate
docker-compose up -d
python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

# Terminal 2 — backend API
cd landrecords
python3 backend_server.py          # serves on :5000

# Then open the frontend
open frontend/index_leaflet.html   # free, no API key
# or frontend/index.html           # Google Maps (needs YOUR_API_KEY replaced)
```

Workflow: click a point on the map → `/api/full-workflow` resolves it via
Member 3 GIS → scrapers run → results show in the sidebar.

### API endpoints

| Endpoint | Description |
|---|---|
| `GET /health` | Backend + Member 3 GIS health |
| `POST /api/resolve-location` | `{latitude, longitude}` → district/taluk/hobli/village/survey |
| `POST /api/run-scrapers` | Run scrapers for resolved location |
| `POST /api/full-workflow` | Coordinates → GIS → scrapers in one call |

```bash
curl -X POST http://localhost:5000/api/resolve-location \
  -H "Content-Type: application/json" \
  -d '{"latitude": 12.847859, "longitude": 77.780424}'
```

## Screenshots

Bhoomi public RTC fetch flow:

![Before fetching survey number](screenshots/bhoomi_public_before_surnoc.png)
![After pressing Go](screenshots/bhoomi_public_after_go.png)
![Fetched RTC document](screenshots/bhoomi_public_after_fetch.png)
![Full RTC document](screenshots/full_rtc_document.png)

Mutation entry previews:

![Mutation preview](screenshots/mutation_preview.png)

High Court pre-submit form (captcha step):

![HC pre-submit](screenshots/hc_pre_submit.png)

## Output locations

```
logs/sarjapura/
├── bhoomi_public/     # RTC document screenshots
├── mutations/         # mutation entry previews + extracted data
├── highcourt/         # per-search JSON/HTML/PNG
└── gemini_extraction/ # Gemini extraction results
```

## Project layout

```
├── main.py                    # orchestrated scraping service entry point
├── backend_server.py          # FastAPI backend (:5000)
├── config/                    # settings
├── database/                  # SQLAlchemy models + connection
├── scrapers/                  # portal-specific scrapers
├── services/                  # cache, captcha, proxy, verification services
├── utils/                     # logging, retry helpers
├── frontend/                  # map UI (index.html / index_leaflet.html)
├── logs/                      # all scraper output
└── SETUP_GUIDE.md             # detailed full-stack setup guide
```

## Notes

- Captcha-protected portals (eSwathu, Karnataka HC) need a human in the loop —
  the runners pause for you to solve the captcha.
- Scrapers are polite-by-default but these are government portals; don't run
  large batches without checking the site's terms.
- For production use, add auth, restrict CORS, and keep credentials in `.env`
  (never commit them).
