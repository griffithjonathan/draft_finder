import aiosqlite
import os
from pathlib import Path

DB_PATH = Path(__file__).parent.parent / "draft_finder.db"


async def get_db() -> aiosqlite.Connection:
    db = await aiosqlite.connect(DB_PATH)
    db.row_factory = aiosqlite.Row
    await db.execute("PRAGMA journal_mode=WAL")
    await db.execute("PRAGMA foreign_keys=ON")
    return db


async def init_db():
    db = await get_db()
    try:
        await db.executescript("""
            CREATE TABLE IF NOT EXISTS venues (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                osm_id TEXT UNIQUE NOT NULL,
                name TEXT NOT NULL,
                lat REAL NOT NULL,
                lon REAL NOT NULL,
                venue_type TEXT,
                website TEXT,
                phone TEXT,
                address TEXT,
                last_fetched TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS beers (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                venue_id INTEGER NOT NULL REFERENCES venues(id) ON DELETE CASCADE,
                beer_name TEXT NOT NULL,
                beer_type TEXT,
                brewery TEXT,
                description TEXT,
                last_scraped TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS scrape_cache (
                venue_id INTEGER PRIMARY KEY REFERENCES venues(id) ON DELETE CASCADE,
                raw_text TEXT,
                last_scraped TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                success INTEGER DEFAULT 0
            );

            CREATE INDEX IF NOT EXISTS idx_beers_venue ON beers(venue_id);
            CREATE INDEX IF NOT EXISTS idx_beers_type ON beers(beer_type);
            CREATE INDEX IF NOT EXISTS idx_venues_location ON venues(lat, lon);
        """)
        await db.commit()
    finally:
        await db.close()
