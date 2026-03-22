# Draft Finder

Find what's on tap near you. Draft Finder shows nearby bars, pubs, and breweries on a map, scrapes their websites for draft beer menus, and lets you filter by beer type.

## Quick Start

### Prerequisites

- Python 3.12+
- Node.js 18+
- (Optional) A free [Google Gemini API key](https://aistudio.google.com/apikey) for AI-powered menu parsing

### Backend

```bash
cd backend
pip install -r requirements.txt

# Optional: set Gemini API key for smart menu parsing
# Without it, the app falls back to regex-based extraction
set GEMINI_API_KEY=your_key_here

python -m uvicorn app.main:app --reload --port 8000
```

### Frontend

```bash
cd frontend
npm install
npm run dev
```

Open http://localhost:5173 in your browser.

## How It Works

1. **Location Search** - Enter a city or address (defaults to Denver, CO). Uses OpenStreetMap Nominatim for geocoding.
2. **Venue Discovery** - Queries the Overpass API (OpenStreetMap) for nearby bars, pubs, breweries, and biergartens.
3. **Website Scraping** - Click "Find Drafts" on any venue with a website. The scraper visits the site, follows menu links, and extracts text.
4. **Beer Extraction** - Menu text is parsed (via Google Gemini or regex fallback) to extract draft beer names, styles, and breweries.
5. **Filtering** - Filter discovered beers by type (IPA, Stout, Lager, etc.).

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Frontend | React 18, TypeScript, Vite, Leaflet |
| Backend | Python, FastAPI, aiohttp |
| Scraping | BeautifulSoup4, aiohttp |
| Menu Parsing | Google Gemini API (free tier) with regex fallback |
| Database | SQLite via aiosqlite |
| Map Tiles | OpenStreetMap |
| Venue Data | Overpass API |

## Project Structure

```
draft_finder/
├── backend/
│   ├── app/
│   │   ├── main.py              # FastAPI app
│   │   ├── database.py          # SQLite setup
│   │   ├── models.py            # Pydantic models
│   │   ├── routers/
│   │   │   ├── venues.py        # Venue endpoints
│   │   │   └── beers.py         # Beer endpoints
│   │   └── services/
│   │       ├── overpass.py       # Overpass API client
│   │       ├── scraper.py        # Website scraper
│   │       ├── menu_parser.py    # Gemini + regex beer extraction
│   │       └── beer_styles.py    # Beer style reference data
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── App.tsx               # Main app layout
│   │   ├── components/           # React components
│   │   ├── hooks/                # Data fetching hooks
│   │   └── types/                # TypeScript interfaces
│   └── package.json
└── README.md
```

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/venues?lat=&lon=&radius=` | Search nearby venues |
| GET | `/api/venues/{id}` | Get venue details |
| POST | `/api/venues/{id}/scrape` | Scrape venue website for drafts |
| GET | `/api/beers` | List all beers (filterable) |
| GET | `/api/beers/types` | List discovered beer types |
| GET | `/api/venues/{id}/beers` | List beers at a venue |

## Cost

**$0.** Every service used has a free tier or is fully open source:
- OpenStreetMap tiles and Overpass API: free, no key needed
- Google Gemini API: free tier (1,500 requests/day), no credit card
- SQLite: local database, no server needed
