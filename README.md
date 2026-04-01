# GeoSpatial Site Readiness Analyzer (OSM)

Production-ready MVP for evaluating commercial site readiness in India using OpenStreetMap services.

## Stack

- Backend: FastAPI (Python)
- Frontend: React + Vite
- Map: Leaflet + OpenStreetMap tiles
- Data APIs: Nominatim (geocoding), Overpass (competitors/POIs/roads)

## Code structure

```text
backend/
  app/
    main.py
    api/routes/analysis.py
    core/config.py
    models/schemas.py
    services/
      geocoding.py
      overpass.py
      scoring.py
frontend/
  src/
    components/
      MapPanel.jsx
      ScoreCard.jsx
    lib/
      api.js
    App.jsx
    main.jsx
    styles.css
```

## Environment setup

### Backend (`backend/.env`)

```env
FRONTEND_ORIGIN=http://localhost:5173
OSM_USER_AGENT=geospatial-site-readiness-analyzer/1.0 (contact: you@example.com)
```

### Frontend (`frontend/.env`)

```env
VITE_API_BASE_URL=http://localhost:8000
```

## Run locally

### Backend

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate
python -m pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

### Frontend

```bash
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173`.

## API

### POST `/analyze-location`

Request:

```json
{
  "location": "Ahmedabad",
  "business_type": "restaurant"
}
```

Example response:

```json
{
  "total_score": 78.2,
  "breakdown": {
    "competitor": 20.4,
    "accessibility": 25.8,
    "poi": 17.0,
    "demand": 15.0
  },
  "score_details": [
    {
      "label": "Competitor density",
      "score": 20.4,
      "max_score": 30.0,
      "reasoning": "Moderate competition indicates an active market with manageable saturation. Competitors found in radius: 8."
    },
    {
      "label": "Accessibility",
      "score": 25.8,
      "max_score": 30.0,
      "reasoning": "Road density is 46.12 highways per sq km in the analysis radius. Higher connected road density typically improves accessibility."
    },
    {
      "label": "POI attractiveness",
      "score": 17.0,
      "max_score": 20.0,
      "reasoning": "Nearby supporting POIs: 24 across 9 categories. Higher POI volume and diversity improve footfall potential."
    },
    {
      "label": "Demand proxy",
      "score": 15.0,
      "max_score": 20.0,
      "reasoning": "Demand proxy uses observable local activity: 8 competitors, 24 POIs, and road density 46.12. Balanced competition plus strong activity improves the score."
    }
  ],
  "explanation": "Site readiness score is 78.2/100. Strongest factor: Accessibility (25.8/30). Main constraint: Demand proxy (15.0/20).",
  "coordinates": {
    "lat": 23.0225,
    "lng": 72.5714
  },
  "formatted_address": "Ahmedabad, Ahmedabad District, Gujarat, India",
  "raw_data": {
    "competitors": [],
    "pois": [],
    "road_network": {
      "road_count": 214.0,
      "roads_per_sq_km": 46.12
    }
  }
}
```

## Deterministic scoring model

- Competitor Density Score (0-30): rewards moderate competition, penalizes oversaturation.
- Accessibility Score (0-30): derived from OSM road density (`highway` ways per sq km).
- POI Attractiveness Score (0-20): based on nearby POI count and category variety.
- Demand Proxy Score (0-20): combines competitor count, POI activity density, and road density.

Final score = sum of all four factor scores, clamped to 0-100 by construction.

## UI behavior

- User enters location and business type
- Backend geocodes location using Nominatim
- App renders Leaflet map centered on analyzed point
- Red layer: competitors
- Blue layer: POIs
- Marker popup shows final readiness score
- Breakdown cards explain each score factor in plain language

## Notes

- Uses only live OSM APIs (no mock/random data).
- Overpass/Nominatim can rate-limit high-frequency traffic; add request caching if needed for production scale.
