import asyncio
import logging
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Query, HTTPException, BackgroundTasks
from app.database import get_db
from app.models import VenueOut, ScrapeResult
from app.services.overpass import search_venues
from app.services.scraper import scrape_venue_website
from app.services.menu_parser import parse_menu_for_beers

logger = logging.getLogger(__name__)

router = APIRouter(tags=["venues"])


async def _query_venues_from_db(db, lat: float, lon: float, radius: int) -> list[VenueOut]:
    margin = radius / 111_000
    cursor = await db.execute(
        """SELECT v.*, (SELECT COUNT(*) FROM beers b WHERE b.venue_id = v.id) as beer_count
           FROM venues v
           WHERE v.lat BETWEEN ? AND ?
             AND v.lon BETWEEN ? AND ?
           ORDER BY v.name""",
        (lat - margin, lat + margin, lon - margin, lon + margin),
    )
    rows = await cursor.fetchall()
    return [
        VenueOut(
            id=row["id"], osm_id=row["osm_id"], name=row["name"],
            lat=row["lat"], lon=row["lon"], venue_type=row["venue_type"],
            website=row["website"], phone=row["phone"], address=row["address"],
            beer_count=row["beer_count"],
        )
        for row in rows
    ]


async def _refresh_from_overpass(lat: float, lon: float, radius: int):
    """Background task: fetch fresh data from Overpass and save to DB."""
    try:
        raw_venues = await search_venues(lat, lon, radius)
        db = await get_db()
        try:
            for v in raw_venues:
                await db.execute(
                    """INSERT INTO venues (osm_id, name, lat, lon, venue_type, website, phone, address, last_fetched)
                       VALUES (?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
                       ON CONFLICT(osm_id) DO UPDATE SET
                         name=excluded.name, lat=excluded.lat, lon=excluded.lon,
                         venue_type=excluded.venue_type,
                         website=COALESCE(excluded.website, venues.website),
                         phone=excluded.phone, address=excluded.address,
                         last_fetched=CURRENT_TIMESTAMP""",
                    (v["osm_id"], v["name"], v["lat"], v["lon"],
                     v["venue_type"], v["website"], v["phone"], v["address"]),
                )
            await db.commit()
            logger.info(f"Background refresh: saved {len(raw_venues)} venues")
        finally:
            await db.close()
    except Exception as e:
        logger.warning(f"Background Overpass refresh failed: {e}")


@router.get("/venues", response_model=list[VenueOut])
async def get_venues(
    lat: float = Query(..., ge=-90, le=90),
    lon: float = Query(..., ge=-180, le=180),
    radius: int = Query(3000, ge=100, le=10000),
    background_tasks: BackgroundTasks = None,
):
    db = await get_db()
    try:
        cached = await _query_venues_from_db(db, lat, lon, radius)

        if cached:
            logger.info(f"Serving {len(cached)} cached venues")
            # Schedule background refresh if data is old
            if background_tasks:
                background_tasks.add_task(_refresh_from_overpass, lat, lon, radius)
            return cached

        # No cache at all -- must fetch synchronously (first-time search)
        logger.info("No cached data, fetching from Overpass (this may be slow)...")
        try:
            raw_venues = await search_venues(lat, lon, radius)
        except Exception as e:
            logger.error(f"Overpass failed: {e}")
            raise HTTPException(
                status_code=503,
                detail="Venue search is slow right now. Please try again in a moment."
            )

        for v in raw_venues:
            await db.execute(
                """INSERT INTO venues (osm_id, name, lat, lon, venue_type, website, phone, address, last_fetched)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
                   ON CONFLICT(osm_id) DO UPDATE SET
                     name=excluded.name, lat=excluded.lat, lon=excluded.lon,
                     venue_type=excluded.venue_type,
                     website=COALESCE(excluded.website, venues.website),
                     phone=excluded.phone, address=excluded.address,
                     last_fetched=CURRENT_TIMESTAMP""",
                (v["osm_id"], v["name"], v["lat"], v["lon"],
                 v["venue_type"], v["website"], v["phone"], v["address"]),
            )
        await db.commit()

        return await _query_venues_from_db(db, lat, lon, radius)

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Venue search error: {e}")
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        await db.close()


@router.get("/venues/{venue_id}", response_model=VenueOut)
async def get_venue(venue_id: int):
    db = await get_db()
    try:
        cursor = await db.execute(
            """SELECT v.*, (SELECT COUNT(*) FROM beers b WHERE b.venue_id = v.id) as beer_count
               FROM venues v WHERE v.id = ?""",
            (venue_id,),
        )
        row = await cursor.fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Venue not found")

        return VenueOut(
            id=row["id"], osm_id=row["osm_id"], name=row["name"],
            lat=row["lat"], lon=row["lon"], venue_type=row["venue_type"],
            website=row["website"], phone=row["phone"], address=row["address"],
            beer_count=row["beer_count"],
        )
    finally:
        await db.close()


@router.post("/venues/{venue_id}/find-website")
async def find_venue_website(venue_id: int):
    from app.services.website_finder import find_website
    db = await get_db()
    try:
        cursor = await db.execute("SELECT * FROM venues WHERE id = ?", (venue_id,))
        venue = await cursor.fetchone()
        if not venue:
            raise HTTPException(status_code=404, detail="Venue not found")
        if venue["website"]:
            return {"website": venue["website"], "status": "already_known"}

        city = ""
        if venue["address"]:
            parts = venue["address"].split(",")
            if len(parts) >= 2:
                city = parts[-2].strip() + ", " + parts[-1].strip()

        url = await find_website(venue["name"], city)
        if url:
            await db.execute("UPDATE venues SET website = ? WHERE id = ?", (url, venue_id))
            await db.commit()
            return {"website": url, "status": "found"}
        return {"website": None, "status": "not_found"}
    finally:
        await db.close()


SCRAPE_TTL = timedelta(hours=24)


@router.post("/venues/{venue_id}/scrape", response_model=ScrapeResult)
async def scrape_venue(venue_id: int):
    db = await get_db()
    try:
        cursor = await db.execute("SELECT * FROM venues WHERE id = ?", (venue_id,))
        venue = await cursor.fetchone()
        if not venue:
            raise HTTPException(status_code=404, detail="Venue not found")

        if not venue["website"]:
            return ScrapeResult(
                venue_id=venue_id, beers_found=0,
                status="skipped", message="No website available"
            )

        cache_cursor = await db.execute(
            "SELECT last_scraped, success FROM scrape_cache WHERE venue_id = ?",
            (venue_id,),
        )
        cache_row = await cache_cursor.fetchone()
        if cache_row and cache_row["success"]:
            last = datetime.fromisoformat(cache_row["last_scraped"])
            if datetime.now(timezone.utc) - last.replace(tzinfo=timezone.utc) < SCRAPE_TTL:
                beer_count_cursor = await db.execute(
                    "SELECT COUNT(*) FROM beers WHERE venue_id = ?", (venue_id,)
                )
                count = (await beer_count_cursor.fetchone())[0]
                return ScrapeResult(
                    venue_id=venue_id, beers_found=count,
                    status="cached", message="Using cached results"
                )

        menu_text = await scrape_venue_website(venue["website"])
        if not menu_text:
            await db.execute(
                """INSERT INTO scrape_cache (venue_id, raw_text, last_scraped, success)
                   VALUES (?, NULL, CURRENT_TIMESTAMP, 0)
                   ON CONFLICT(venue_id) DO UPDATE SET
                     raw_text=NULL, last_scraped=CURRENT_TIMESTAMP, success=0""",
                (venue_id,),
            )
            await db.commit()
            return ScrapeResult(
                venue_id=venue_id, beers_found=0,
                status="no_menu", message="No draft beer menu found on website"
            )

        beers = await parse_menu_for_beers(menu_text)

        await db.execute("DELETE FROM beers WHERE venue_id = ?", (venue_id,))
        for beer in beers:
            await db.execute(
                """INSERT INTO beers (venue_id, beer_name, beer_type, brewery, description, last_scraped)
                   VALUES (?, ?, ?, ?, ?, CURRENT_TIMESTAMP)""",
                (venue_id, beer.get("beer_name"), beer.get("beer_type"),
                 beer.get("brewery"), beer.get("description")),
            )

        await db.execute(
            """INSERT INTO scrape_cache (venue_id, raw_text, last_scraped, success)
               VALUES (?, ?, CURRENT_TIMESTAMP, 1)
               ON CONFLICT(venue_id) DO UPDATE SET
                 raw_text=excluded.raw_text, last_scraped=CURRENT_TIMESTAMP, success=1""",
            (venue_id, menu_text[:5000]),
        )
        await db.commit()

        return ScrapeResult(
            venue_id=venue_id, beers_found=len(beers),
            status="success", message=f"Found {len(beers)} draft beers"
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Scrape error for venue {venue_id}: {e}")
        return ScrapeResult(
            venue_id=venue_id, beers_found=0,
            status="error", message=str(e)
        )
    finally:
        await db.close()
